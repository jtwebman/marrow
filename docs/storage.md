# Storage design

How `pkg/store` keeps data safe and fast. `plan.md` says what we promise; this says how. The rules marked **R1** to **R58** are the ones a crash could expose, so each has a test, and the model in S2-2 checks the ones about ordering.

## The short version

- A database is `app.db` (pages) and `app.db-wal` (the log). While it is open it may use files for old row versions and rows that don't fit in memory. For a standalone database these are `app.db-history-1`, `-2` and so on, and `app.db-temp`. Named databases include their database ID in those paths.
- Pages have a **number** that never changes and a **slot** in the file that does. Writing a page always uses a free slot, and a **page map** says which slot holds which page.
- A **checkpoint** is a page map that's safely on disk. Nothing it points to is overwritten until the next checkpoint has fully replaced it, so a crash always finds a whole tree.
- A commit is safe once its log records are flushed. After a crash we load the last checkpoint, replay the log, then undo whatever didn't commit.
- Rows change in place. The old version goes to **history**, append-only files, so it can be bigger than memory and survives a crash without ever growing `app.db`.

### The server's maintenance catalog

A server started with `--root` stores the directory in the catalog tree of `postgres.db`, under key byte 18 followed by the database name. The row contains the high and low halves of the file ID, the owner's role number, the state and a SQL object identifier (OID). The first commit of a new name allocates the OID from the maintenance store. Retries keep it and reusing a dropped name allocates a new one. File checks always use the full 64-bit file ID. Building, ready and dropping have codes 1, 2 and 3. The store commits that row through `postgres.db-wal`. A standalone file and a database opened with the library's `open_in` do not need this catalog.

Before granting a connection or changing the directory, the helper checks that `postgres.db` and `postgres.db-wal` still name the files it has open. It checks an open child's data file and WAL the same way before sharing the store or closing it for a drop. When choosing a store to evict, the helper keeps any pair it cannot verify locked and tries the next idle store. These checks use filesystem identities and need no directory listing. Even an identical copy would miss later writes to the original file. The directory must stay private throughout the operation.

The maintenance writer handles one SQL directory change at a time. A client can withdraw a queued request by disconnecting. Once the writer takes the request it finishes the operation even if the client leaves. Check `pg_database` on `postgres` after reconnecting if the result was lost.

Creation reserves an open-store slot and flushes the building row before creating files. An explicit retry reads the durable ID and can start an absent pair, publish a complete staged pair or open an already published pair. It verifies the ID and catalog stamp before writing to existing files. For a published pair it flushes the directory again in case the rename was visible after a failed flush. It prepares the catalog and runs the normal final checkpoint before committing ready. An incomplete pair, backup or different database stays untouched. Login never runs this recovery.

Only a ready row allows selection. The directory helper checks it for each connection, including when the file is already open. The file ID must agree before recovery writes. If a commit is visible in memory but its log flush failed, the helper remembers the name and log position. It refuses that name until the log is durable or the maintenance store reopens and recovers. A failed flush for one name leaves other databases available.

Before accepting clients, `marrow serve --root DIR` walks the catalog one name at a time. Each step resumes strictly after the previous key, releases its snapshot, then handles a building or dropping row. The server logs each child failure with the name and SQLSTATE and continues to the next entry. Ready stores stay closed. A failure reading the maintenance catalog or an outstanding commit that still cannot be flushed stops startup. The server keeps the maintenance database locked throughout recovery and serving.

A drop first closes the idle store and locks the data file. It checks the header against the recorded name and ID and checks the WAL against the header. Only the pair and history, redo and temporary files named for that database ID may occupy the reserved names. Links, alternative spellings and files from another use of the name stop the drop.

The directory helper keeps the lock while it commits dropping. Before removing anything it rechecks the identities and exact lengths of the data file and WAL, along with the names and file identities of all sidecars. It removes the sidecars first, then the WAL, then the data file. After each step it flushes the directory and rechecks the identity and length of each remaining file in the pair. It removes the catalog row last.

A retry of a durable drop may find the pair, just the matching data file, or neither file. It refuses a lone WAL or sidecars without the pair. Before removing a remaining WAL it repeats the directory flush even if no sidecars are visible, since a previous flush may have failed. The role remains an owner through cleanup. Each change checks the old ID, owner and state, so a stale request cannot remove a new database that reused the name. The network listener still serves a single file.

## Pages

- **Size:** a power of two from 4 to 64 KB, fixed when the file is made and stored in its header. The default is 8 KB: as fast as 16 KB in memory, and half the bytes to read and write past it (`docs/speed.md`). Keys can be up to an eighth of a page, 1,014 bytes at 8 KB; Postgres allows about 2,700.
- **Header of every page:** checksum (XXH64 of the rest), page number, LSN of the last change, kind, tree number, level, and the database's random ID.
- **Tree pages** also carry **fences**: the lowest key the page may hold and the first key it may not.

### Page map

- A radix tree of map pages. Each entry is 16 bytes: the slot, flags and the page's checksum. A map page is found from the page number alone, and three levels cover about 1 TB at 8 KB.
- The entry's checksum is the "parent also stores it" promise. A page read from disk must match its own checksum, its own page number and database ID, and the checksum in the map. That catches flipped bits, writes the disk lost, and writes that landed in the wrong place.
- A freed page's entry keeps the LSN at which it was freed, so replay can skip older records for it.
- Map pages live in the page cache like any other page and count against the same budget.

### Slots and free space

- Two bitmaps, stored as pages with each checkpoint: slots in use and page numbers in use. They're small (16 MB for 1 TB) and stay in memory.
- The first 64 KB hold the two header copies, 32 KB apart so one bad spot is unlikely to hit both. Slots start after that.
- For a database in a root, each header stores the filename alongside the database ID. Byte 1200 is its length, followed by up to 66 bytes including `.db`. A zero length means standalone. Both valid copies must agree. The reader compares the stored bytes to the supplied name and never uses them to construct a path. A portable backup omits this name. Restore takes the new name from the destination when opening in a root.
- A slot is in one of these states: free, used, or **waiting** (replaced, but a checkpoint on disk or a backup still points to it).

## Log (`app.db-wal`)

- **LSN:** a byte position in the log that only ever grows.
- **Regions:** the file is made of regions, reused in any order. Each is as big as 16 pages: 128 KB with pages of 8 KB, so that a small database has a small log. Region `n` holds the LSNs from `n` times that. Its header has the database ID, `n`, and an **epoch**: how many times the database has been opened for writing, with random bits below that count. The header is stored at both ends of the region, because losing the one that starts an epoch would hide everything after it. If a checkpoint is slow, the log adds regions, which are filled with zeros and flushed first (R33).
- **Epoch limit.** The high 32 bits count openings. Once the count reaches 2^32 − 1, another open fails with `54000` before writing either file. Wrapping to zero would make replay skip newer commits. A physical backup also needs another epoch for restore, so the last opening refuses new backups. Export the data through the open connection before closing it.
- **R44. Closing cuts the file,** or it would stay as big as the busiest moment made it. After the last checkpoint only the region at the end is still needed, and any that a session wrote since. Those that lie too far back are copied to the front first: the bytes and a flush, then the headers and another flush, and only then the cut. After a crash or a failed flush in between, a region can be there twice, with the same bytes. The first is used, but not before its headers are surely on disk (R56), because the other may be reused then. As many regions stay as a new database has, or as `Bytes` asks for, all with room behind them, so that a full disk doesn't matter at the next opening. While a backup reads from the log, or once writing has stopped, nothing is cut. If cutting fails, the file is only longer than it has to be.
- **Batches:** records are written in batches. A batch has its length, start LSN, epoch, where the previous batch ended and its checksum, the LSN known to be flushed when it was written, and its own checksum.
- **R1. Flushed sectors are never written again** until their region is reused. Batches start on a 4 KB boundary, so a torn write can only hurt data nobody was promised.
- **R2. A commit is confirmed only after a flush that covers its commit record.** One flush covers every batch written before it started, so many commits share it.
  For a named database, the log writer checks both directory entries against the file identities it recorded at open. It checks before writing the batches and again after flushing the WAL. If either check fails, writes stop and the commits stay unconfirmed. A failure after the flush can still leave the commits on disk for recovery.
- **R3. A change shows to others only after its commit is flushed.** Otherwise someone could read, and pass on, data that a crash then takes away. Snapshots move forward once per flush, for all its commits at once, in log order.

### Records

- A record describes one atomic change to one or more pages: for a row change, the tree page; for a split, every page involved. A row change also names the place in history where the old version goes, but not the old version itself (see History). It's replayed page by page, and a page is changed only if its LSN is older than the record's.
- No full page images are needed after a checkpoint, as Postgres has to log, because we never overwrite a page in place and so can't tear one.
- A record is at most a page and a half: a whole page and a few keys. Bigger values are split over overflow pages, one record each.
- **Some records hold a whole page,** without its blank part. A split holds the new right page, because the left one may already be newer on disk, and then nothing else has those rows. A merge, a new root level and a new page work the same way.
- **The log's writer sits behind a gate,** so any helper thread can ask for a flush. One flush serves everyone who was waiting. An event loop never does it itself.

## Checkpoint

One writer thread does every write to `app.db`: checkpoints, and pages that must leave memory. It alone changes the page map and hands out slots; everyone else only reads the map. Only one checkpoint runs at a time, beside normal work. Checkpoint N+1 does this:

1. Note the log's end as `B`. This is where replay would start.
2. Collect the list of open write transactions and their newest history record. One whose commit record is already in the log is listed as committed, even if it isn't flushed yet; otherwise recovery would undo it.
3. Write every page that was first changed before `B` to a free slot. The page map changes only once the write has finished. Nothing has to be flushed for that: until a header points to the new map, a crash can't show these pages, nor those written since the last checkpoint because memory ran short. **R17. A page is marked as changed before its record enters the log,** so the checkpoint can't miss one that's changing right now.
4. Write the changed map pages to free slots, lowest level first, then the bitmaps and the transaction list. A list of the changed ones says where in memory each is. If that's ever wrong, writing stops and the last checkpoint stays: a map page left out would point to slots that other pages use by now. The writer thread writes no other pages until this is done. **R5. So the saved map is exactly the map at one moment,** never a mix. **R21. The log is flushed up to when the list of used page numbers was copied.** Otherwise the list could call a page free because of a change that a crash then loses, and the page would be handed out while still in use.
5. **R4. Before the header is written, the log is flushed past `B`, past when the lists were copied, and past the last change on any page the map points to. Then the history of every change up to there whose transaction isn't finished and flushed is written and flushed too.** It has to come after step 4 has fixed the map. History that only readers want never has to be flushed, because no reader survives a crash.
6. Flush the data file. **R6. Everything the new header can reach is flushed before the header is written.**
7. Write header copy A and flush. Then write header copy B and flush. Each header write carries a number one higher than the last.
8. **R7. Only now** may the slots that only checkpoint N used, and the log before `B`, be reused.

For a named database, the writer checks the data file and WAL against their directory entries before starting a checkpoint, before cleanup at close and again before releasing the WAL in step 8. If either identity cannot be verified, writes stop. A checkpoint on the old handle could otherwise let Marrow trim the WAL while the visible data file still needs it.

**Why both copies first:** if only A said N+1 and A were later damaged, we'd fall back to B and checkpoint N, whose slots had been reused. With both written before any reuse, whichever copy survives is safe to use. If neither is valid, we say so and stop.

**R8. When a page is replaced, its old slot is freed at once only if no checkpoint can point to it:** it was written after the latest freeze, and no freeze is running. Otherwise it waits for the checkpoint that no longer has it (and any backup, R26) to finish.

SQLite's 2010 to 2026 corruption bug was a checkpoint and a writer disagreeing about whether the log could be reused. R5, R7 and R8 are our versions of that spot, and S2-2 must break each one on purpose and see it caught.

## Opening and recovery

A creator locks `app.db-new` before making the WAL. It flushes the WAL and the directory before writing the data headers. It flushes the new data file before renaming it to `app.db`, then flushes the directory. A standalone creator can reuse an empty log. It leaves a staging file with a valid named header alone.

In a root, a retry with creation enabled can publish an unfinished pair. Only `app.db-new` and `app.db-wal` may occupy that name. Marrow locks the staging file and checks the exact initial image, including the two checksummed headers, filename and zero padding. Every WAL region must have its original two headers and an empty body. After checking the catalog stamp Marrow verifies both files again under the same lock. The first header was flushed before writing the second, so a retry rewrites and flushes the second first. No additional identity file is needed. Partial or ambiguous pairs stay in place.

After publication the database ID separates files left by different uses of the same name. For example, a database with ID 99 can use `app.db-99-history-1`, `app.db-99-history-1-redo` and `app.db-99-temp`. Opening by full path uses the same names. Before recovery, Marrow checks the reserved names under the file lock and refuses unexpected files, alternative spellings and links. The directory must stay private while the database is open.

During restore Marrow creates `app.db-99-wal-new` and new history files exclusively. Before resuming, it checks the WAL against the backup and checks previously restored history blocks and their zero padding. If a file cannot be verified, the restore stops and leaves it intact.

Marrow rewrites the verified temporary WAL and history blocks without truncating them in case the last flush failed. It checks each file's ID and length when reopening it. Before renaming the WAL, Marrow repeats both checks on the WAL and requires the final name to be free. Before writing the database headers, it checks the IDs and lengths of the backup, WAL and all restored history files. The expected WAL length comes from the verified log pieces in the backup.

Every start is the same, crash or not. **R43. Whatever is refused stays as it was, byte for byte,** with every file beside it: first come all the checks, and only then the first write. So `find_store` does steps 1 to 4 and changes nothing, and `begin` does the rest. In between, whoever uses the store looks at its **stamp**, up to 1 KB in the header that's given when the database is made and never changes. It can't be kept in a table, because after a crash that may be only in the log. A backup is checked the same way before it's unpacked, except for its pages.


1. Lock `app.db`. If someone has it, fail with "in use".
2. Read both header copies and take the valid one written last. Read the checkpoint's lists. Once all checks have passed, write both copies again, flushing after each, before anything may be reused, because after a failed flush what we just read may exist only in the system's memory. **R19. If only one copy is valid, rewrite the damaged one first;** otherwise start with the one written last, since the other is surely on disk. The model found this: rewriting the only good copy first lets a second power cut destroy both.
3. For a named database, check both headers of each WAL region before writing. A valid header belonging to another database stops the open, even in an unused region. If a torn header fails its checksum the other copy can still establish ownership. Follow the log from `B`. Stop at the first batch that isn't valid or doesn't chain to the one before.
4. **R9. Tell a torn end from damage.** Batches and epoch starts say how much was already flushed. If any of them proves more than we can read, confirmed data is damaged: refuse to open and say so, and never quietly cut the log short. The limit: if the very last batch is damaged and nothing later vouches for it, it looks the same as a torn write. A backup may have taken a commit that the damaged database then loses, and then the backup is the one to keep.
5. **R10. Don't trust the log's end until it's really on disk.** After a killed process, or a failed flush, we may be reading the system's memory, not the disk. Only ordinary batches prove what was flushed, because they're written only once an opening has fully finished. An epoch start doesn't: it may itself be only in memory. Every batch past the proven point is copied, never rewritten where it is.
6. For a named database, recheck the file IDs and exact lengths of the data file and WAL against the inspection in steps 2 and 3. Flush the folder, then write the headers as in step 2. **R11. Then start a new epoch, in two flushes.** Write the copies in a new region and flush. Then write the epoch start, which says which LSN it continues from and where the copies end, and flush again before accepting work. With one flush for both, a power cut could keep the start and lose the copies. Leftover batches from before have an old epoch, so they can never join the log later. That includes leftovers of an opening that was itself cut short: the next one may not see it and pick the same count, but its random bits differ. The checkpoint header names its epoch, so an old epoch start can be reused with the rest of the log before `B`.
7. Replay. Old versions that replay makes again keep the same place (R22). Then undo every transaction with no commit or finished rollback, using its history, and finish the cleaning of those that committed. **R36. This isn't logged as far back as replay went, and is safe with the checkpoint after it.** If it's cut short, the next opening replays the same log and does it again, so opening needs no room for more log on a full disk. What a transaction did before the checkpoint is undone after that new one, and logged, so another crash partway carries on where it stopped. **R20. An undo record holds the restored row itself,** because its history may be gone by the time it's replayed. **R37. Replay never needs an old version that it didn't make again itself, unless the transaction is unfinished at the end of the log.** The checkpoint may have saved one page before a transaction's change and the next after it, so replay makes only some of its old versions again. Those it doesn't are on disk only if the transaction was unfinished when that checkpoint was written (R4). So replay notes where there's a gap between two it made, and doesn't look the missing ones up to find its way.

**R45. A transaction that didn't commit, and needs a page that can't be read, is left as it is.** That goes for damage and for a disk that fails to read. Only what such a transaction did before the checkpoint is left, because its old versions are on disk since then. The database opens, the rows that aren't undone yet stay locked, and everyone reads them as they were before. `session.open` hands the transaction to the cleaner, which tries again about once a second, and so does each opening. Until it's undone, the history files it may need stay, and a backup is refused with the page's error, because it would lack those old versions. Cleaning up after a commit is left the same way, but only an opening tries that again, and until then it only costs room.

**What the log brings back is another matter: if replay needs a page that can't be read, the database doesn't open.** The log is then the only place that still has the last confirmed changes to that page. Going on would make a checkpoint, let go of that log, and lose them for good, even if the page can be read again tomorrow. The same goes for undoing what replay itself did (R36), because its old versions are nowhere but in the log. This shows only in step 7, after the first writes. Those keep the checkpoint and the log, so nothing is lost, and the next try finds the same damage. To go on without the page, open a backup.

**R12. A missing or foreign log is an error,** and so is a missing history file that undo needs. Copying `app.db` without its log would silently lose commits, so opening fails with a clear message. A separate salvage command can open what's there.

### What's read may be only in memory

**R56. Before anything is used again, whatever it was needed for until now must surely be on disk.** If a program is killed, or a flush fails, the next opening can read what never reached the disk. After a failed flush, Linux may even call it saved, so flushing again doesn't help: only writing it again does. This is all that opening reads and then relies on:

| What | What would go wrong | Why it can't | Test in `pkg/store` |
|---|---|---|---|
| Both copies of the header | Slots and log that only an older header needs are reused | Written again and flushed, one after the other, first of all (R19) | "a second fault while the file is opened again leaves the last checkpoint, wherever both are" |
| Pages, the page map, the lists | Replay takes a page for newer than it is on disk, and the log that would mend it goes | No header points to a page that wasn't flushed before the header was written (R6). What was written later can't be found from it | "a second fault while the store is opened again keeps each confirmed transaction whole, wherever both are" |
| Old versions in history | A change can't be undone any more | Those from before the checkpoint were flushed before its header (R4), and replay makes the later ones again (R22) | "a second fault while history is opened again leaves every old version that was safe, wherever both are" |
| The newest batches in the log | Commits are shown and then lost | Copied to the new epoch and flushed (R10, R11) | "a second fault while the log is opened again loses nothing, wherever both are, .." |
| How much was flushed, as a batch says it | A torn end is taken for proven | It's written only after that flush worked, so it's true even if it's read from memory | the same |
| The start of the newest epoch, and of those before it: several openings in a row may have failed to flush theirs | Regions of an older epoch are reused, though without these starts they're all there is | Until this opening's own start is on disk, it uses only regions that no reading of the log since the checkpoint could want, whichever starts are there. If those aren't enough, it first writes the headers of the start it read again and flushes them, one at a time. From then on that epoch replaces all others from its place on | "an epoch that an opening couldn't flush counts only once it's on disk", for the second and third opening too. "commits that two openings copied, but whose epochs never reached the disk, aren't written over", "two openings that fail anywhere, and a power cut anywhere in the third, lose nothing", "up to five openings in a row .." |
| A region that's there twice, because cutting the file was cut short | The original is reused, and the copy's headers were never on disk | The copy's headers are written again and flushed, one at a time, before that. Its other bytes were flushed before it had headers | "a region that was copied while the file was cut counts only once it's on disk" |
| The mark of a region that has its room | A full disk stops the log | Written only once the zeros are flushed. If the mark is lost, the region is made again | "every crash and disk fault keeps confirmed records when room is set aside only now and then" |
| The names of the database, its log and its history | Commits are confirmed in a file that's gone after a power cut | The folder is flushed first of all | "a database whose making was stopped anywhere keeps what's confirmed in it later" |
| A backup, and what's been unpacked from it | It's half unpacked, and looks whole | The log and history are flushed under their names, then the folder and the backup, and the header comes last. If only one copy of it is there, that one is written again before the backup's note in the other's place goes | "a backup survives two faults in a row, wherever both are, while it's opened for the first time: .." |
| The length of the main file | Pages are written where the disk has no room | Not believed: only the header says how many slots there are | "a second fault while the file is opened again .." |
| The length of the log and of history files | The disk may have less room than it seems | Not needed for what's confirmed. After a failed flush and then a full disk, a change waits or is refused until there's room | "while the log can't be written for want of room nothing new starts, and once there's room all goes on" |
| How many epochs there were | Two openings pick the same count | Their random bits differ, so neither takes the other's batches for its own | "a second fault while the log is opened again .." |

Closing says nothing when cutting the log fails, because nothing depends on it: the file is only longer.

### How recovery undoes changes a checkpoint already wrote

Pages holding uncommitted changes may be written at any time. That's safe because a checkpoint that points to them first puts the log record and the old version on disk (R4). So wherever a half-finished change survives, its old version does too. If only the log record survived, replaying it makes the old version again, at the same place. The checkpoint's transaction list plus the log tell us which transactions to undo and where their history starts.

### How a transaction bigger than memory commits as one

Its changed pages and its history are written out as memory fills, and all of it can be undone. Committing is one small log record. Before that record is flushed, recovery undoes everything; after it, nothing. The log doesn't have to keep the whole transaction, only what's newer than the last checkpoint.

### What a failed flush does

- **Log:** the database stops accepting writes at once and never tries that flush again, because Linux may report success the second time without having written the data. Everyone waiting to commit gets an error saying the outcome is unknown. Reading still works, and shows only confirmed data. Reopening runs recovery, which decides from what's really on disk (R10).
- **History:** the same as the log. Pages that depend on it are never written (R4). A file that can't even be opened just then, as with too many files open, stops nothing: nothing was flushed, so the same bytes are written again to the same place the next time. The same goes for a new file whose folder can't be flushed, which starts with opening the folder: nothing relies on that file yet, so it's left alone or removed, and a new one is made.
- **Data file:** the checkpoint is abandoned and writes stop too. No header points at the new slots, so the old checkpoint and the log are untouched.

A **write** that fails because the disk is full stops nothing for good. In the data file or history, the checkpoint is given up and can be tried again, and nothing it wrote counts. **R38. In the log, the batches that couldn't be written stay in memory and are written again to the same place, in the same order, before anything after them.** Nobody was told that they're safe, and no flush failed, so nothing on disk is in doubt. Until that works, no new change starts. With room set aside, this only happens where the disk doesn't let us write over our own zeros (see Disk space). **The header is the exception:** if it can't be written, whatever the reason, writes stop until the database is opened again. If the new header had reached the disk after all, the next checkpoint could overwrite pages it points to.

## Transactions and history

- **Transaction number:** 64 bits, given at the first write, never reused.
- **Row:** its values, the number of the transaction that last changed it, and a pointer to its previous version. Both can be dropped once everyone can see the row, but only together with a log record, because replay must find the row exactly as it was (R22).
- **Commit list:** which transactions are unfinished, and where in the log the others committed. Kept in memory only. After a restart, everything still in the tables is committed, so the list starts empty.
- **Reading:** take the row if its transaction is ours or committed before our snapshot. Otherwise follow history back until one is. The transaction is looked up while the row's page is locked: if it's rolling back, it could otherwise undo the row and end in between, and look committed.
- **Our own changes always show,** also those the same statement just made. So a statement that reads what it changes, or that stays open while others change it, takes a number for its step first, and leaves out what later steps made (`docs/cursors.md`).
- **Writing:** if the row's last change isn't finished and isn't ours, wait for that transaction, and for its flush once it commits (R3). If it committed after our snapshot, read committed finds out what became of the row (below) and looks at it again, and repeatable read fails with `40001`.
- **Row locks** are the unfinished change itself. Rows that are held without a change (`FOR UPDATE`) are noted in memory only (R52 to R55, R58).
- **Deadlocks:** a transaction waits for everyone who's in its way, and for a table or an advisory lock also for whoever is before it in the line, so before waiting we follow all of them (`pkg/store/waits.blood`). If it leads back to us, fail with `40P01`, unless the line is part of the circle: then those who only wait for their turn may go out of turn.
- **Giving rows back before the end:** going back to a savepoint does that, and so do a row that was held and then not wanted, a key that was kept while an old version was read, and an `INSERT .. ON CONFLICT` that takes back what it had begun. Whoever waits for one of those rows looks again, or they'd wait for nothing and could look like part of a deadlock. All others go on waiting: if two had each given back something else and woken each other, they'd never find out that they wait for each other. Who's stopped by a change notes how often that row was given back, and if that's more by the time it wants to wait, it doesn't.
- **Rollback and savepoints:** walk the transaction's history backwards, undoing each change and logging the undo.
- **A snapshot is one number:** how far the log was flushed when it was taken. A commit is visible if its record is before that, which is R3 without any extra bookkeeping. The commit record enters the log, and its place enters the commit list, under one lock; otherwise a reader could look in between and see the same commit both ways.
- **The commit list is short:** a snapshot also remembers the next transaction number. Whatever has that number or a higher one began later and is hidden without looking. So the list only needs unfinished transactions, those that some snapshot saw running and that committed since, and those with cleaning left. A reader that stays for 10 minutes doesn't make it grow. A transaction that's in neither can be seen by everyone. A number below which that's true for all is kept beside it, so most rows need no lookup.
- **Transaction numbers** run from 1 through 2^62 − 1. The checkpoint must have room for the next number, which must be higher than every transaction in its list. At 2^62, requests for a new number fail with `54000`. Existing transactions can finish and snapshots can still read committed rows.
- **The oldest snapshot:** each loop keeps a list of its own snapshots, and takes the flushed position while holding that list's lock. The cleaner reads the flushed position first and the lists after, so it can't miss one.
- **Time limit:** a snapshot can be cut off when its time is up, and what only it needed then goes. A reader checks after every step whether its snapshot still counts, and throws away what it read if not. A write checks too, with the row locked: a conflict it should find may be forgotten by then.

### Indexes and old snapshots

Rows change in place, so an index can't point at one version of a row. It doesn't have to: **an index is a tree with versions of its own, read with the same snapshot as its table.**

- **An entry is a row** in the index's tree. It has the indexed values, and the key of the table's row. Changing an indexed value deletes one entry and inserts another, in the transaction that changes the row. The old entry stays as a deleted row's marker for as long as some snapshot can see it, like any other deleted row, and goes the same way.
- **R38. Whoever finds an entry must read its row with the same snapshot and transaction.** Every change brings the index in step before the statement ends, so at each commit the index equals its table. What a snapshot shows is the state after some commits, so an entry it shows leads to a row it shows, with the values the entry has. An old snapshot sees the old entry, and through history the old row. If there's no row, the file is damaged (`XX001`).
- **R39. A new index is used only by snapshots that are newer than it.** The table is held from before the first row is read until the commit, so at that commit the index equals the table. An older snapshot doesn't find the index in the catalog. The one exception is a repeatable read transaction that makes an index itself: its snapshot is older than the entries, so it keeps the index up to date but doesn't read by it.
- **The condition still runs for each row.** The index only says where to look, so it may leave too much to read, never too little.

### What a change does

Under the leaf's lock: check who changed the row last, work out where the next old version will go, build the new row pointing there, and put it in the leaf. If it doesn't fit, nothing has changed, and the leaf is split first. Then the old version goes to history, and last the log record, which holds the new row, the transaction and that place.

- **R22. Replay puts an old version back in the very place it had.** The log names it, and replay finds the row exactly as it was, so the bytes are the same too. Rows, old versions and undo records can then point at history without anything having to be translated. This replaces the earlier plan to use new places after a crash.
- **History's order follows the log's:** the old version is in memory before its record enters the log. So "flush the history up to LSN x" means: read the log's end, then write out every block with unfinished changes. A page with a later LSN waits for the next flush (R4).
- **Every record names the change before it,** and an undo record names the next one to undo. So replay knows how far each transaction got from the log alone, even if the checkpoint's list of transactions is newer than the place replay starts.
- **A row can say which step of its transaction changed it** (`Txn.next_step`, `Change.step`). A statement that must not change a row twice asks for a step of its own, and then knows its own changes from earlier ones. The first step of a transaction takes no room, and later ones four bytes in each row.  So does the marker of a deleted row, which lets a reader leave out what its own transaction did from some step on (`store.View.step`): each part of a statement must see the rows as they were before all of it. Steps never go back, also when a savepoint does.
- **A deleted row leaves a marker** in the leaf: just its last change. It's removed when nobody can see the row any more.

### Rows that move to another key

An update that changes a row's primary key deletes it under the old key and inserts it under the new one. Whoever waited for the row, or still sees the old version, must be able to follow it, as Postgres does.

- **R41. The marker of a moved row holds the key it went to** (`Write.Move`). It's an ordinary part of the row, so the log, replay, history, undo and backups carry it like any other, and it goes when the marker goes. An ordinary delete leaves no key.
- **R42. The insert under the new key is the transaction's very next change after the move.** So its history record names the marker's as the change before it. That tells it from other rows that came through the same key, also in the same transaction. Long values are therefore stored before the row leaves its old key, and its indexes are brought in step after it has arrived.
- **Following a row** (`Store.trace`, `pkg/store/trail.blood`) takes two snapshots: one that shows the row under the key we know, and a new one. It goes back through the key's versions from the newest one, passing over whatever the new snapshot doesn't show, until it meets the version we know. The last thing it saw before that is what happened first: nothing or a change (the row is still here), a delete, or a move. After a move it goes on under the new key in the same way, down to the version that this move brought. Another row that has taken the old key is therefore never mistaken for ours.
- **What the caller's own transaction made of the row counts too.** The newest version is its own, and that's what it gets. But if others took the row away since the first snapshot, a row of the caller's own that stands there now is another one. That the caller deleted the row itself isn't told: a statement asks `Store.last_change` for that.
- **Only tables have such markers.** An entry of an index is deleted and inserted without a trace, so whoever found a row through an index follows it in the table, and never looks for its new entry.
- **Nothing it needs can be gone,** because the first snapshot is still held (R13), and everything it reads is newer than that. It keeps its place when it has to stop.
- **It costs one look into history for each change since the first snapshot,** and only for rows that someone changed under us. A row that went back and forth between two keys many times in between makes it read the same versions again for every move.

### Keys that others need

A foreign key needs the row that it refers to until the transaction ends, but not the rest of that row (`pkg/store/keeps.blood`). So a transaction can **keep a key**: any number of them can keep the same one, others can change the row's other columns, and whoever wants to delete the row or move it waits.

- It's in memory only, as a hash of the tree and the key, because a crash ends every transaction. Two keys with one hash only make someone wait for nothing.
- **R48. A key is kept in the same step that sees the row, with its leaf locked, and a delete or a move asks for keepers with the leaf locked too.** So one of the two always comes first. A row that an open transaction added isn't there yet, and one that it deleted makes the keeper wait.
- **R49. A keeper that commits counts until its commit is flushed.** Before that no snapshot shows the row that needs the key, so whoever deletes the other one couldn't find it.
- **R50. A key is kept until the transaction ends or goes back to before the change that needed it.** Undoing a change gives up what was kept right after it. If all keys of a tree are kept instead (R51), that goes with the first of them.
- **R51. The number of keys is limited** by memory: 64 to 16,384 for each transaction. Past that it keeps every key of the tree where it has the most, and then nobody else can delete anything there until it ends, nor change another unique key if it kept one of those.

### Rows held without a change

`FOR UPDATE` and its kin hold a row without changing it (`Store.hold_row`, and `Store.hold_key` for `FOR KEY SHARE`). So does an `UPDATE` or `ON CONFLICT DO UPDATE` that must look at a row once more before it changes it. Postgres writes such a lock into the row. We don't: writing means a new version, a log record and a page to write out for each row that's only looked at, others would take the row for a changed one (`40001` for whoever keeps to an older snapshot), and it couldn't be shared. We note it in memory beside the kept keys, which are the weakest ways to hold a row. A crash ends every transaction, so nothing is lost with it.

| Holds the row | goes together with |
|---|---|
| `.Key`: a foreign key to the primary key | all but `.Update` |
| `.KeyShare`: `FOR KEY SHARE`, and a foreign key to another unique key | `.Key`, `.KeyShare`, `.Share`, `.NoKeyUpdate` |
| `.Share` | `.Key`, `.KeyShare`, `.Share` |
| `.NoKeyUpdate`, and a change that leaves all unique keys as they are | `.Key`, `.KeyShare` |
| `.KeyUpdate`, and a change of a unique key other than the primary key | `.Key` |
| `.Update`, a delete and a move | nothing |

Postgres has four: the first and the fifth are ours, so that rows which refer to `id`, as most do, keep nobody from changing an `email` that's unique too.

- **R52. A row is held in the same step that sees it, with its leaf locked, and whoever changes it asks for holders with the leaf locked too.** So one of the two always comes first, and what the holder saw is still true when it has it.
- **R53. Holding a row changes nothing that a snapshot shows.** `hold_row` says `.Changed` only if someone's commit since the given snapshot changed or deleted the row.
- **`.KeyShare` goes on beside a change that isn't over** if that leaves all its unique keys alone. The row as it was before that change must then be as the snapshot shows it, so `hold_key` goes back through the versions of that transaction, as `keep_key` does. If the row was deleted on the way, even if it's there again, it waits.
- **R58. All of a row's unique keys are held at the row,** never at the entries of an index, so everyone who's in the way is met at one place before anything has changed. Otherwise an `UPDATE` would have the row already when it finds that a key is held, and if the holder then wants the row, that's a deadlock.

  An `UPDATE` compares the values: only one that really differs makes it a `Write.Rekey`. That's a bit in the row's change (`Change.rekeys`), next to its step, so whoever needs the keys while the change isn't over can tell whether they stay. Unique indexes with a condition or an expression don't count, because no foreign key can refer to them. A foreign key to another unique key finds the row through the index with a snapshot, and then keeps it only if nobody has changed it since (`Store.keep_keys`); if someone has, it looks again, because another row may have the key by now.
- **R54. A row is held until its transaction ends or goes back to before that.** `Txn.mark` and `Store.go_back` count what was held as well as what was changed, and whoever waits then looks again. A statement gives a row up earlier (`let_go_rows`) only once its own change keeps the others out, or else tells whoever waits (`free_rows`).
- **R55. Each place counts against the memory budget before it's taken** (`KEEP_COST`, 160 bytes, once for each transaction and row). If there's no room it's `53200` for that statement, and the server goes on. Unlike with kept keys (R51), it never turns into holding the whole table, because then two workers with `SKIP LOCKED` could find nothing to do.
- **Waiting:** a transaction waits for everyone who is in its way at that moment (`Waits`), so one that shares a row with two others is found in a circle through either. Whoever ends or goes back has `Desk` wake those that wait, and they look again. Nobody lines up: a row that's shared all the time can keep someone from changing it for long, as in Postgres.
- Rows are noted by a hash of the tree and the key. Two with the same hash only make someone wait, or skip a row, for nothing: with 64 bits that's one chance in 10 to the 13 for a row among a million.

### Changes that belong to no transaction

A sequence's next number must move on at once for everybody, and rolling back mustn't bring it back. So `Store.overwrite` gives a row another body outside any transaction.

- **R46. An overwritten row keeps the mark of the transaction that last changed it, and no old version is kept.** Whoever could see the row sees the new body, and whoever couldn't still can't, so a sequence made in a transaction that rolls back goes with it. The change is logged like any other to a page, but it names no transaction, so nothing undoes it. It's safe once the log is flushed past the LSN that `overwrite` returns. Rolling back a delete would bring back an older body, so nobody may delete the row and overwrite it at the same time: whoever overwrites holds the object together with others, and whoever drops it holds it alone (R31).

`pkg/catalog/counters.blood` hands out the numbers with it. A sequence has a row that says what it's like, which changes like the rest of the catalog, and one that says how far it may have come, which only `overwrite` moves.

- **R47. A number goes out only once a row that's past it is on disk.** So a crash can leave numbers out but never brings one back, also if the transaction that took it never committed. The same goes for `setval`: it answers once its row is flushed.
- **Numbers are taken in batches,** 32 at first and up to 1,024 when somebody had to wait for one, and the next batch is begun as soon as one is in use. Commits flush it in passing, so a statement hardly ever waits for a flush of its own, and never for another transaction.
- **A clean stop gives the rest of the batches back** just before the last checkpoint. Only a crash leaves a gap.
- **What a transaction changes about a sequence comes with a row of its own for the count.** `ALTER SEQUENCE` with options, `RESTART` and `TRUNCATE .. RESTART IDENTITY` give the sequence another count number and start that row where the old one stood. So all of it goes away if the transaction rolls back, and nobody else sees the new count before it commits. They hold the sequence alone; those who take numbers hold it together.

### Cleaning up after a commit

Some old versions leave work behind when nobody can see them any more: a deleted row's marker, and big values the new row no longer uses. The history record says which, and only transactions that have such records are cleaned.

- **R23. A committed transaction with cleaning left counts as unfinished for history:** R4 and R13 apply to it, and the checkpoint lists it with the place its cleaning has reached. So a crash never leaves markers or values that nobody will find. Recovery finishes the cleaning before it deletes history.
- **R24. Cleaning frees a big value's pages in a fixed order, its first page last, and each freed page's log record says how many are done.** The value's length then tells which page is next, so after a crash no page is freed twice, even if its number has a new owner by now.
- **A deletion marker is put back by undo only if its own transaction isn't settled yet.** Once everyone sees that commit, its cleaning may already have passed, and the marker would stay for good. So undoing a row that was put over a settled marker removes the key instead.
- **R25. The pages of a big value are listed in history before they're made,** a group at a time. The list goes in the log too, because replay can't find it in any page. If the transaction doesn't commit, undo frees the ones that exist. Each value page names the transaction that made it, because an unused number may have gone to someone else.

### Making and dropping trees

`CREATE TABLE`, `DROP TABLE` and `TRUNCATE` make and drop whole trees as part of a transaction. Each leaves a history record with the tree's number and root, so undoing frees a tree that was made, and cleaning after the commit frees one that was dropped. Until then its pages stay as they are, and older snapshots read on in it. `TRUNCATE` is a new, empty tree put in the place of the old one.

- **R29. A tree is freed from its last page back, and only after every earlier commit has been cleaned up after.** The last leaf's big values go first, counted as in R24. Then the leaf goes in one log record with its parent's link to it, so after a crash what's left is still a tree, and its last leaf is where to go on. The root goes last, which tells everyone the tree is gone. Earlier commits come first because they may still have markers and values to remove in it.
- **R30. An object number is never used again,** and the log says a batch of 64 is taken before the first is handed out. The header keeps the count at each checkpoint, when that part of the log goes. A tree's pages carry its number, so a page that has moved on to another tree can't be taken for one of the old tree's.
- **R31. Whoever changes rows of a table holds it together with others until the transaction ends; whoever drops, empties or alters it holds it alone.** Whoever only holds rows, for `FOR UPDATE` or a foreign key, has it as `ROW SHARE`, and `LOCK TABLE` can take all of Postgres's eight modes, which go together as in its table of conflicts (`Hold`, `pkg/store/locks.blood`). So nobody writes to a tree that was dropped, and nobody drops one with unfinished changes in it. Readers hold nothing, because their snapshot keeps what they read; Postgres makes them wait. The locks are in memory only, by object number. A lock isn't given before the last commit it had to wait for is flushed (R3), and those who wait for one of the five stronger modes get it in the order they asked. New holders who'd be in their way queue behind them, so a busy table can still be dropped. Waiting goes through the same list as for rows, so deadlocks are found. A statement that waited goes through its steps from the start, and keeps its place in the line meanwhile. If it leaves the line, or gives a table back before it's over, whoever waits for it is told (`Desk.tell_freed`), or they'd wait for ever.
- **R57. A transaction that keeps to one snapshot changes a table only if that snapshot still shows the table as it is.** Otherwise it would change the rows and leave out an index that it doesn't see, or skip a rule. `Store.lock` checks it each time, also for a table that the transaction holds already, and stops with `.Outdated` (`40001`). So whoever changes rows can't forget it, however the transaction came to hold the table. The store remembers when a committed statement last changed each object (`Changing`). It records writes to relation, type and schema rows and objects for which that statement requested `SHARE` or stronger. Going back to a savepoint discards later changes. The memory budget allows 256 KiB for up to 4,096 objects, including space for removing old entries and growing the map. If a commit would exceed the limit, every object counts as changed through the newest position in the log among the entries and the incoming commit. Concurrent commits can reach the list in either order. Catalog planning collects locks in `DefinitionLocks`. A plan that has work to do must check them against the snapshot and pass the resulting `CheckedDefinitions` to the writer. A plan with no work may stop there. `lock_as_it_is` remains for foreign keys looking up a table with a fresh snapshot, sequences, `LOCK TABLE` and maintenance. Domains aren't held by the tables that use them, so `check_domains` looks at those. The test is `pkg/marrow/held_tests.blood`.
- **Locks last until the transaction ends,** also when it goes back to a savepoint. Postgres then gives them back. Keeping them only makes others wait longer.

### History (`app.db-history-1`, `-2`, ..)

- **Append-only files of up to 64 MB,** numbered in order, which grow by one or more blocks at a time. A block is as big as 8 pages: 64 KB with pages of 8 KB. Workers share up to 16 blocks to add to, and never more than half of those that fit in memory, so there's always a full one to write out when room is needed. (Each worker used to have its own. Then a few idle ones could hold all the memory for history, and everyone else waited for ever.) Flushed 4 KB sectors are never written again, as in the log.
- **Cleaning up is letting go of a file.** A reader needs everything since it started, so files mostly become free oldest first. One where nothing is needed any more goes even if some of its blocks were never used, as long as that's less than half. Up to 64 MB of them are kept and renamed to the next number when room is needed, and the rest are deleted.
- **Split by size, not by time:** a busy minute could be gigabytes and a quiet one nothing.
- **Not copied into the log.** Replaying a change finds the row exactly as it was, so it can save the old version again. That keeps the log small.
- **Usually never written to disk:** a block nobody needs any more is dropped from memory. It's written only when a checkpoint saves a page with an unfinished change (R4), or memory runs short. A commit never waits for it. Its room on disk is made before it's handed out, though (R34).
- **R13. A block or file is dropped only when no snapshot and no unfinished rollback can need anything in it,** and the end of every transaction in it is flushed to the log. This is checked as transactions end. It doesn't wait for the time limit on transactions, which only bounds how long history can be held. Deleted rows and dropped tables are removed for good at the same moment.
  - For a commit, that means every snapshot starts after it. For a transaction that was undone, it's enough that every snapshot was *taken* after the undoing ended, even if the log wasn't flushed that far yet: its rows are all back, so nobody who comes later finds a way to the old versions. Without this, a small delete right after one that was too big for a full disk would keep the very history whose room it needs.
- **R18. A file number is never used again.** A row points to a file number and an offset, so an old pointer can never reach newer data. Opening starts above every history file on disk and every number used in the log, and at least as high as the next number in the checkpoint. The checkpoint can store up to 2^36 as the next number, so the last usable file is 2^36 − 1. After that, reads still work and a change that needs a new history file fails with `54000`.
- **During recovery, old versions made again go back to their own place** if memory runs short, but only whole sectors of them. A sector that may also hold something from before the checkpoint is never written, because nothing can make that again if the next power cut spoils it. No file is made longer this way or made again; what belongs in one that's gone goes to `app.db-history-N-redo`, which opening deletes. If the disk is full, it stays in memory.
- **Every open that finds something to do ends with a checkpoint, and only then takes over the old files for their room,** because no reader survives a restart. Until that checkpoint is safe, history from before the crash is still needed.

## Trees and threads

- Tables are stored in primary key order; without a key, by a hidden row number. Secondary indexes store the primary key.
- **Finding a leaf:** each loop keeps its own copies of upper pages, with the cache position of each child as a hint. It locks only the leaf. Measured: 16 million lookups a second on 4 threads, against 3.7 million with a lock on every page (`docs/speed.md`).
- **R14. After locking a page, check its number, kind, tree, level and fences.** The kind matters because a freed leaf's number can go to a big value of the same tree. A stale copy can then only send us to the wrong page, never give a wrong answer; if the check fails, refresh and start again from the top. The version number only saves work, and correctness never depends on it.
- **Scans** copy matching rows out of one leaf, unlock it, and find the next by its fence. There are no links between neighbours to keep right.
- **A page that can't be merged at once is remembered.** The page beside it may not be in memory, or too many pages may be waiting to be written. In a table bigger than the cache that's the usual case, and a queue or a log with a retention time would then grow for ever. So whoever cleans up or rolls back puts such a page on a list, and the cleaner merges it when it has nothing else to do, reading what it needs. It uses the same steps and log records as any merge, so a crash in between is nothing new.
  - The list takes at most 64 KB, half of that for rollbacks, and is only in memory. A page that can't be read 8 times comes off it, so one damaged spot can't keep the cleaner busy.
  - **What it misses:** pages on the list at a crash, and a rollback that empties more pages than the list takes, some hundreds. Those stay nearly empty until a row goes into them, a page beside them runs empty, or someone runs `VACUUM`. Until then only rows with keys in between can use their room.
  - **A page with changes of an open transaction isn't merged,** however empty it looks. If a big delete were rolled back after its pages were merged, they'd all have to be split again, and a full disk may have no room for that.
  - **`VACUUM` goes through every page** of a table and its indexes, from the leaves up, and merges what's nearly empty. When two branches become one, it looks at the pages below them once more, because two of those are neighbours only now. Its place is the lowest key of the page it's at, so it goes on there after any stop and never begins again. It keeps no snapshot, or nothing could be cleaned up meanwhile.
- **The root's page number never changes.** A full root moves its contents into a new page below it; a root with one child takes that child's contents back.
- **Splits and merges** are the only thing that locks several tree pages: parent, then children left to right. A split is worked out in copies first, and dropped if the page's LSN has moved on since it was found full. If the parent is full too, it's split first and the step starts again. A leaf less than a quarter full merges with a neighbour if the two fill at most three quarters of a page. The log comes after tree pages. History needs no lock, because each loop has its own block. That one order means no deadlocks.
- **Every page of a change stays locked while its record enters the log,** new pages included, and a new page's number counts as used before that (R17).
- **A freed page's number is used again only after the page map says it's free** and its slot has been let go.
- **Tries are counted.** Other threads can send a search back to the root a few times. After 12 tries it walks down holding each parent while it looks at the child, which proves whether the tree is damaged; after 40 it lets other work go first. 
- **R15. No lock is held while waiting** for the disk, a flush or another transaction.

### Big values

- A value that doesn't fit beside its key goes to pages of its own, in groups: one **list page** and the data pages it names. The list page starts with data too, so a value a little too big for its row takes just one page. A byte's place follows from its offset, so reading from the middle only walks the list pages.
- Every value page names the value's first page and its own place in the value, so a reader sent to a page that has moved on notices.
- Values are written back to front in steps that can stop, and nothing points to one until it's finished. Freeing one reads only its list pages, and goes from the last group to the first (R24). A crash in the middle of writing one leaves pages that recovery frees (R25).

### Waiting without blocking

One event loop serves thousands of connections, so storage never blocks it. A call either finishes or returns **what it's waiting for**, having changed nothing:

- a page that has to be read
- a block of the temporary file that has to be read or written
- another transaction
- a flush
- memory or disk space

The caller sets the query aside and tries the same step again when told to. Helper threads do the disk reads, flushes and checkpoints. A program using Marrow as a library gets a plain call that waits.

`pkg/desk` is where sessions ask and helpers answer:

- Every request has a number that's never used again, so an answer that comes too late isn't taken for the answer to something else.
- Whoever waits for a row looks once more after joining the queue, because the holder may have ended just before.
- **Once any file couldn't be flushed, nothing may be changed,** and everyone who waits for a row is told. The holder can't finish any more, so they'd wait for ever.
- One flush answers everyone who asked before it. "Committed" is only sent after checking that the flush got that far.

## The catalog

`pkg/catalog` keeps schemas and tables as rows in a tree of their own, so making and changing them is transactional like everything else.

- **It's the first tree of every database:** tree 1, whose root is page 0. The first opening makes it in one transaction, with the schema `public`. A crash in the middle leaves an empty database, and the next opening does it again.
- **One tree holds everything,** and the start of a key says what kind of row it is: schemas by name, tables and indexes by schema and name, everything about one table together, and the names of constraints. `pkg/catalog/layout.blood` lists them.
- **Versions:** later versions can add columns to the end of a row and new kinds of rows without changing the format. Anything else raises the format number. **Until version 1.0 only a database of the very same format is opened,** and there's no code that converts older ones: any other is refused before anything in it changes (`0A000`, R43), and people move their data with a dump. The catalog's format, the version of the tables that say how languages sort, and the default collation are in the stamp in the file's header. The file has a format number of its own beside it, with the same rule.
- **Defaults and checks are kept as their author wrote them,** together with the time, time zone and date order their literals were read with, so `'now'` or `'01/02/2026'` keep meaning what they did. The rules of a time zone with a name come from the Marrow that opens the file, though: if a country changes its clocks, a default such as `'2030-07-01 12:00 Europe/Paris'` follows once Marrow knows. Stored times never change, because they're kept in UTC.
- **A table's stamp** is a new object number each time anything about it changes, kept beside its name. A cached definition counts only if its stamp is what the snapshot shows, so nobody ever uses a wrong one.
- **Statements that change tables look at what there is now,** not at what the transaction's snapshot shows, as in Postgres. They lock what they find, and look again with a new snapshot if a lock was new. Creating a table holds its schema together with others; dropping a schema holds it and its tables alone.
- **Whoever writes to a table** holds it first, and finds it again with a new snapshot if that was new. With a snapshot that's kept, a table that has changed or gone since gives `40001` (R57).
- **A statement remembers the catalog rows it has read** until its snapshot changes. A worker keeps one old version from disk at a time, so a step that needs two and starts over after each wait would never finish.
- **Names are taken before anything else is made.** If two transactions make the same table, the second waits for the first, and then looks again.

## Memory

- One budget covers the page cache, changed pages, the commit list, open transactions, table locks and query work. Page frames are allocated when the database opens. Everything else asks the budget first and gets `53200` if it's spent.
- **At most three quarters of the cache, and never the last 16 frames, may hold changes that aren't on disk.** Without that limit, a step that needs several pages at once could keep pushing out the one it had just read.
- Unused pages leave the cache first; changed ones are written to a free slot, and then leave.

- **A statement pays before it starts:** for its plan, and for all that running the plan takes whatever its rows are like (`Plan.room` in `pkg/run/working.blood`). Without that it gets `53200` at once, after a helper has had one chance to clean up. Nobody waits in a line for memory.
- **A 32nd of the limit is set aside for that** (`Shares.starts`, `take_to_start`), out of what the page cache would have. So small statements can start while others use up all the rest. A bigger one takes ordinary memory, or some of both.
- **What rows need after that is asked for as they come:** values of 512 bytes and more, sorts, groups and hash tables. Batches between two steps start at 4 KB and grow as long as there's plenty.
- **A COMMIT is never refused for want of memory because of its checks.** What a deferred foreign key takes at the end is paid when the row changes (`Late.add` in `pkg/run/late.blood`), and beyond that it may use the last sixteenth.

- **What each client has is on its tab** (`pkg/store/tab.blood`). A thread works for one client at a time, so whatever it takes and gives back between `begin_turn` and `end_turn` is that client's. `take_shared` is for what belongs to nobody, such as connections and the state that they pass on.
- **Messages have the last sixteenth to themselves** (`take_buffer`), so they don't make queries fail. Beyond that they count like everything else.
- **Work that can use the disk instead** asks as `Need.Elastic`, and is refused once three quarters of what isn't set aside are taken, so big sorts don't take the last memory from small transactions.

## The temporary file (`app.db-temp`)

- **It's made when it's first needed,** and removed when the database closes. On reopening, Marrow tries to remove what a crash left. For a named database, it only removes a temporary file seen in the locked root scan whose ID and length still match. If that check fails, recovery continues and the occupied name blocks new temporary writes. Nothing in the file is needed after a crash, so it's never flushed and isn't part of a backup.
- **A named database creates its temporary file exclusively.** It keeps the original handle open and checks each helper's handle against that file ID before reading, writing or truncating. It also checks the name before removal. A replacement or an extra hard link stops the operation.
- **Before the final checkpoint,** once the helpers have stopped and no blocks or calls remain, Marrow removes the file so the checkpoint and history reserve can use that space. If removal fails, Marrow tries again before releasing the database lock.
- **Blocks** are 64 KB, or down to 8 KB where memory is short. The lowest free one is always taken, so the end of the file comes free and is cut off while the database runs.
- **A step asks for a block and stops** with `Stop.Temp`. A helper thread does it with `do_temp`, and the step then takes the result. If the owner goes away meanwhile, the block and its buffer's memory stay taken until the helper is done. Otherwise its write could land in a block that's someone else's by then.
- **A checksum in every block** also covers which opening of the database, which tape and which place it was written for. So a block from before a crash, a lost write or a write to the wrong place is found, not only damage.
- **Failures hurt one statement.** Unlike a failed write to the log or the database, they say nothing about committed data.
- **It may take 10 GB,** or `temp_mb`. Postgres has no limit by default, but then one careless query can fill the disk, and nobody can commit.

## Disk space

On a full disk nothing is lost, and everything that doesn't add data goes on:

| | On a full disk |
|---|---|
| Reading | always works |
| Commits, rollbacks, cleaning up | go on, because room for them was set aside before the changes were made |
| Deletes | go on after other changes have to stop, and make room for them |
| Everything else | fails with `53100`, having changed nothing |
| Opening the database again | works, and so does deleting from it |
| Once there's room | the next change makes the files bigger and goes on |

- **Room is real zeros,** written and flushed before anyone counts on it, so a full disk shows up when we ask for room and not halfway through a page. Files grow ahead of need, by half as much at a time if the disk refuses, down to what still fits.
- **R16. A checkpoint can always finish.** It's what sets old slots and the log free, so without it nothing else could ever go on.
- **R32. Before a change is made, there's room for it, for the checkpoint after it, and for the one after that.** Two, because the slots that a checkpoint replaces are free only once it's done, and because the lists it writes stay in use until the next.
  - The writer thread works out how many pages may wait to be written, from the free slots and the most that map pages and lists could take. Everyone else only compares: changed pages, plus three for each change that's being made right now (a split changes three), must stay under that number. Counting changes one by one keeps this exact. Map pages are never removed, so for them the highest page number ever used counts, and the list of numbers is never longer than that. The alternative was to guess ahead how many pages a whole operation needs.
  - Writing a page uses up a slot, so it lowers the number before the page stops counting as changed.
  - Ordinary changes leave some slots for deletes, and deletes leave half of those for ending transactions and cleaning, which leave nothing. That's twice 8 slots in a new database, twice 32 in one with 400 pages, and a bit more for each 512 after that: undoing deletes can split pages again, and a small database has few to split. The log is shared out the same way: half a region, and a quarter.
- **R33. The log has room to be opened once more.** After a crash, opening copies whatever isn't surely on disk to a new place (R11) and starts an epoch. So a change needs room for its own record, for a second copy of everything not yet proven, and for two regions. A new region gets a mark once its zeros are flushed. A region without one, left behind by a power cut, may have no room behind it and is made again.
- **R34. A block of history is handed out only when all of it is on disk as zeros.** So a checkpoint can always write out the history it needs (R4). Some blocks are kept for deletes alone, in files of their own: deleting a row saves its old version too. Once nothing needs a file of theirs any more, all its room is theirs again. When room is short, deletes get their least first, then other changes get one block, and only then comes the rest of what deletes should have. Otherwise a full disk would never take another row, however many were deleted.
- **Pages aren't merged while deleted rows go back into them.** They look nearly empty then, but would only have to be split again, into more pages than before. Every failed delete would leave less room for the next.
- **R35. Backups give way.** When a change needs room, the writer first tries to make the files bigger, then makes a checkpoint, and as the last resort ends every running backup, which may be what holds the old slots, log and history. The backup then fails with a clear error. That's better than refusing changes for as long as someone reads a backup slowly.
- **After a power cut,** a file may be longer than what we flushed, with nothing behind its end. So opening trusts only the slots the header counts, the log regions with a mark, and all but the last block of each history file. The rest is filled with zeros again.

### How much is set aside

Three things, and each has a least that one change needs, whatever the size of the database:

| | At least | Grows with the database to |
|---|---|---|
| Slots | what R32 counts for one change, and 8 more | a quarter more than there are, up to 32 MB |
| Log | 5 regions (640 KB) | a quarter of what's in use beyond that, up to 32 MB |
| History for deletes | 2 blocks (128 KB) | an eighth of the database, up to 2 MB |

- **Why the least is enough at any size:** a page, a region and a block are all counted in pages of this database, and so is the biggest change. It dirties three pages, logs one record of a page and a half at most, and saves one old version, which fits in a block several times. None of that depends on how many rows there are. So R32 to R34 hold for a new database as they do for a big one, and what grows is only how much can be done before the next checkpoint, and how much one transaction can delete on a full disk.
- **Why 5 regions:** one is in use, and one is next. Both may have to be copied when the database is opened after a crash, and one more is left if that opening is cut short too. The number itself promises nothing: every change asks for what R33 says, and the file grows if that isn't there. Five is what R33 comes to in a small database, so a new one starts with them.
- **History after a clean close.** With `Share`, Marrow keeps spare space up to a quarter of the database's size, or the least if that's more, capped at 64 MB. A root can have many more databases than open slots. When the automatic reserve is divided among them, each closed database keeps at most its delete reserve and one ordinary block for reopening. The same limit applies with `Bytes`. With `Nothing` it keeps no spare history.
- **Named databases** normally keep this space in `app.db`. After the final checkpoint Marrow trims excess history and cuts the WAL (R44), so the reserve can use the space they free. It writes and flushes zeros beyond the slots counted by the header before removing the spare files. If that fails, the spare files stay. If the disk fills during the write, Marrow tries to truncate the partial extension so other databases can use the space. A file held by a backup or still needed for undo never enters the spare list. Standalone databases keep their spare history files.
- **On reopen** Marrow confirms the headers and completes recovery before reclaiming the unused tail. It makes history blocks ready before growing the database for new pages. If space runs out it releases the tail and retries immediately. The tail holds no row data. A crash during this transfer can leave less spare space, and recovery never trusts the length of the tail as proof of space.
- **Many threads at once** each count as if they needed room, also those that are about to be refused. Someone who would have room alone is never told that the disk is full. They try again.
- **Undoing never needs more than was there:** rolling back needs a record and up to three pages for each row, and gets them from what ordinary changes and deletes leave (R32). It doesn't save old versions, so it needs no history.

**How much belongs to the kind of storage, not to the engine,** so whoever opens a database says it:

| `Reserve` | For | What it does |
|---|---|---|
| `Share` | files on a disk, the default | as in the table above |
| `Divided` | a fixed number of open databases in a root | divide the automatic growth limits by the number of places, keeping the minimum needed for a change in each open database |
| `Bytes` | someone who wants more or less | roughly this much beyond the least: half of it for deletes' history, a quarter for the log, a quarter for slots, and an eighth for blocks of history ahead of need. Files don't grow ahead by more than that |
| `Nothing` | databases in memory, and in a browser, where zeros would use up the site's quota | see below |

The library's option is `reserve_mb` and the server's `--reserve`: without it `Share`, with 0 `Nothing`, and any other number is that many MB of `Bytes`.

It isn't kept in the file. The next opening may say something else, and then sets aside what's missing.

### With nothing set aside

No zeros are written ahead of a change. A full disk may stop every change, deletes and rollbacks too, until there's room. Nothing is lost, and nobody is told that something is safe before it is:

- **Slots** are added one at a time. **R39. The data file has no holes:** a page is written at most right after the end of what's there, and if an earlier write failed and left a gap, that's filled with zeros first. So the slots a header counts are always real, and an opening that does set room aside can trust them.
- **The log** takes a new region when it needs one. **R40. A region that's used without zeros behind it says so in its header.** An opening that does set room aside fills it with zeros before it counts on it again.
- **Each block of history gets a file of its own,** and only if it has to be written at all. So R34's rule for old files, that all but the last block is real, trusts none of them. Files nobody needs are deleted and not kept.
- **If the log can't be written,** the batches wait (R38). New changes fail with `53100` at once. A commit whose record is among them fails with `08007`, because nobody can say yet whether it will last: it does as soon as there's room, and it's gone if the program ends before that. The log is tried again once a second, and whenever someone wants to change something.
- **A checkpoint that finds no room is given up** and tried again later.
- **Opening may fail** with `53100` on a full disk, because it needs a new region for the log. Nothing changes then.

### Warnings

- **Once a minute at most, and only if something was written since,** the server looks at how much of the disk is free. It warns in its log when less than a tenth is left (10 GB on a big disk), or when the disk would be full within half an hour if it goes on like this. It warns again each time what's left has halved, and says so when there's room again.
- **Blood has no way to ask how much is free yet,** so that part sits behind a service of our own, `front.DiskSpace`, whose only real layer says that it doesn't know.
- **What works without it:** as soon as a file can't be made longer ahead of need, the log says that the disk is full and only what was set aside is left. That's before the first change is refused. With nothing set aside it says so when that happens. It repeats it every 10 minutes at most.

### What this costs

All files of a database together, with 8 KB pages, after closing it:

| | Before | Now |
|---|---|---|
| new | 9.1 MB | 1.2 MB |
| one small table | 11.1 MB | 1.2 MB |
| and one change | 11.1 MB | 1.4 MB |
| 10 MB of rows | 37 MB | 22 MB |
| 100 MB of rows | 144 MB | 115 MB |

With nothing set aside, the new one takes 0.2 MB, and 0.4 MB with a table and a row. While a database is open its log can be much bigger, because checkpoints come after 16 MB of it at the earliest. Closing cuts it (R44), and a crash leaves it as it was until the next closing.

**What it doesn't cover:**

- **File systems that never write in place** (btrfs, ZFS, APFS) and some quotas can refuse to write over our own zeros. That's an ordinary full disk then: a checkpoint fails and is tried again, and so is writing the log (R38). Only a header that can't be written stops all writes until the database is opened again. Nothing is lost.
- **A rollback can need more pages than it gives back,** if others have filled the room its rows left. When even the last of the reserve is gone the statement fails with `53100`. Nothing is lost.
- **A rollback that can't go on,** for want of room or because a page or an old version can't be read, isn't the session's any more: `Desk.hand_over` gives the transaction to the cleaner, which goes on with it as soon as it can, and tries again about once a second. One that can't be undone holds up neither the others nor cleaning. The session gets a new transaction at once, or its next statement would commit what's half undone. After a failed `ROLLBACK TO` the whole block has failed. The rows stay locked until they're undone. If nothing may be written any more, that's when the database is opened again.
- **The deletes' own history is limited:** 128 KB in a small database, 2 MB in a big one, or what `Bytes` says. A transaction that deletes more than that at once is refused, so delete in smaller parts. If long transactions keep it all in use, deletes have to wait for one of them to end.
- **One block that's still needed keeps the room of its whole history file,** up to 64 MB, because a place is never used twice (R18).
- **Every crash while opening** on a full disk uses up a little of the log. There's surely room for one, and usually for several.

## Backups

A backup is what a power cut would leave behind: the last finished checkpoint, the log from its `B` up to `E`, and the history on disk that undoing needs. **`E` is how far the log was flushed when the backup started.** So it shows that moment: every commit that was confirmed before it, and nothing that couldn't have been. Opening one is ordinary recovery, which is tested far more than anything written only for backups could be.

This differs from the first plan, which took a new checkpoint and chose `E` at the end. Now everything a backup needs is fixed when it starts. Nothing piles up in the log while a slow reader takes hours, starting takes no disk work, and it also works after a failed flush has stopped all writing. Make a checkpoint first to keep the log part short.

- **R26. Nothing a running backup needs is reused or deleted,** unless it's ended for its room (R35). The slots of its checkpoint, the log regions from `B` to `E`, and the history files with rows of transactions that weren't finished and flushed at `E`. Other checkpoints go on meanwhile, and everything else is reused as usual. A slot that only a backup needs is left out of the saved list of used slots, or a crash would lose it for good.
- **R27. `E` is read while the list of history blocks is locked.** Otherwise a commit could be flushed in between and its old rows dropped, and the backup would have nothing to undo it with.
- **The caller pulls.** `backup_some` hands over about a megabyte, and the store never waits for whoever reads it. A pipe that's stuck holds disk space, never a thread. Any thread can call `end_backup`; a step that was busy then fails, because what it just read may already have been reused.
- **Every page is checked against the page map,** not only against its own checksum, so a lost or misplaced write shows too. The map is read first, and boiled down to 8 bytes for each megabyte. Then the pages are read in the order they lie in the file. If a stretch doesn't match, its pages are checked one by one, and the backup fails with the number of the damaged page. Log and history are checked as well.
- **Memory** is counted against the budget: 4 MB, and 3 bytes for every slot. If there's too little, the backup is refused before it holds anything.

### The file

Front to back, so it can go down a pipe: a note where a database has its header, the pages without the gaps between them, the page map rewritten to match, the lists, the log, the history, a list of those last two with their checksums, and two sectors that say it's whole. The very last sector is the real header.

- **R28. Nothing takes an unfinished backup for a database.** The note isn't a header, and the end has the total length, so one that's cut off anywhere is refused with a clear error. `create_backup_file` also gives the file its name only once all of it is flushed.
- **It's one file, and `open_store` opens it.** The first time, it takes out the log and the history, flushes them, and only then puts the header in place. A crash before that leaves the backup as it was. From then on it's an ordinary database, so keep a copy if you need the backup again. We didn't want a separate restore program: a backup you can only open with another tool is one more thing to get wrong on a bad day.
- **It isn't opened next to a log with other changes in it.** That log may be all that's left of a newer database.
- **A damaged page in a backup** shows when it's read, as in any database. Damage to the lists, the log or the history shows when it's opened.
- It has the same database ID as the original.

## Where each ACID promise is kept

| Promise in `plan.md` | Kept by |
|---|---|
| All or nothing, even across a power cut | R4, R17, R20, R37, R45, recovery's undo, one commit record |
| Creating and changing tables too | The catalog is ordinary rows, and whole trees are made and dropped with the transaction (R29 to R31) |
| A commit that breaks a rule changes nothing | Checked before the commit record; rollback uses history |
| Read committed and repeatable read | Snapshots, history, R3, R13, R14, R41, R42 |
| No row refers to one that isn't there | R48, R49, `pkg/run/bonds.blood` |
| A row that's held stays as it is | R52, R54 |
| Refuse levels we don't have | Not storage's job: S2-7 and S3-4 |
| Confirmed means on disk | R1, R2, R10, R56 |
| A number from a sequence never comes twice | R46, R47 |
| A failed flush stops writes | "What a failed flush does" |
| A crash can't leave a half-written tree | R5 to R8 |
| A full disk loses nothing | R16, R32 to R36, R38 to R40 |
| Damage is spotted and never overwritten | Checks in the page map, both header copies, R9, R12, R45 |
| Stopping is the same as being killed | There's one way to open: recovery |

## What we decided against

- **History inside `app.db`:** one long reader would bloat the main file, and the space is hard to give back. InnoDB moved its history out for that reason.
- **One history file with reused space:** it needs a table of what lives where, and replay could write over newer history. Numbered files need neither.
- **Using the log itself as history:** nothing extra to write, but one long transaction, such as a big load, would keep the whole log from its start.
- **Overwriting pages in place,** as Postgres and InnoDB do: it needs full page images or a second copy of every write to survive torn pages.
- **A copy-on-write tree,** as LMDB does: changing one row rewrites every page above it, and only one writer can work at a time. The page map keeps the crash safety without either cost.
- **Old versions in the table,** as Postgres does: it needs vacuum.
- **An LSM tree,** as RocksDB does: fast writes, but slower lookups and background merging, and lookups are what we're judged on.
- **Showing commits before they're flushed:** shorter waits on busy rows, but readers would have to track what they depend on. It could come later as a measured change.

## What the models checked

Five models in `pkg/model` try every order of steps at small sizes: checkpoints, the log, undo with readers, cleaning up after deletes, and the pages of big values. Each rule they cover is also broken on purpose, and every break is caught. They found these holes. The rules above avoid every one:

- Reopening rewrote the only good header first, so a second power cut could lose both (R19).
- One flush for the epoch start and its copies could lose a confirmed commit (R11).
- Trusting an epoch start that never reached the disk made a good log look damaged (R10).
- Replay needs the restored row in the undo record (R20).
- **Replay could wipe out an old version** (R22). A transaction changes row A, a checkpoint starts, it changes row B, and both old versions share a sector on disk. The checkpoint has A's page but not B's change. After a crash, replay makes only B's old version again. Writing that sector out without reading it first loses A's, and a second crash can't undo A. So replay writes only sectors that it made again from end to end.
- **A list of big value pages could be lost** (R25, R4). A transaction lists its pages, and a checkpoint starts and finishes before any is made. R4 used to flush only the history of pages that were written, and there were none. After a crash the list is before `B`, so replay doesn't make it again either.
- **A deleted row's marker could stay for good** (R23). T1 deletes a row and commits, T2 inserts it again, T1's cleaning finds nothing to do, and T2 rolls back.
- **The list of transactions could be newer than `B`,** and replay then linked old versions in a circle. That's why every record in the log names the change before it.

They also showed that flushing before every page write, as R4 used to say, isn't needed: once before the header is enough. It has to reach `B`, though, and not just the newest change on a written page. Otherwise a commit after that change is listed as committed and then lost in a crash, and nobody undoes it.

They're small: two pages, up to three changes or commits and two crashes, one backup of a checkpoint while others come and go, or two big values of two pages, or one of three, plus random runs with up to five changes. They don't cover splits, the memory budget, a full disk, or history files being deleted halfway. The real code still has to pass the crash harness in `pkg/faultdisk`, and `pkg/store/full_tests.blood` fills the disk at every write in turn.

## Still open

- **History file size:** 64 MB is a guess until it's measured.
- **A very big unfinished transaction makes opening slow,** because it's undone before we accept work, and so do deletes that a long reader kept from being cleaned. Its rows could stay locked and be undone in the background instead.
- **Refetching upper pages after splits** isn't measured under heavy writes.
