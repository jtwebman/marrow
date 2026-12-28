<?php

// The steps of a program in PHP. A step that fails doesn't stop the others.

$lines = [];

/** What the step found, printed after its name. */
function show(mixed ...$found): void
{
    global $lines;
    $lines[] = '  '.implode(' ', array_map(fn ($x) => is_string($x) ? $x : json_encode($x, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR), $found));
}

/** The SQLSTATE of an error. */
function code(Throwable $e): string
{
    for ($at = $e; $at; $at = $at->getPrevious()) {
        if ($at instanceof PDOException) {
            return (string) ($at->errorInfo[0] ?? $at->getCode());
        }
    }

    return $e::class;
}

function step(string $name, callable $work): void
{
    global $lines;
    $lines = [];
    file_put_contents(getenv('STEP_FILE'), $name);
    try {
        $work();
        echo "step $name: ok\n";
        foreach ($lines as $line) {
            echo $line, "\n";
        }
    } catch (Throwable $e) {
        fwrite(STDERR, "step $name: $e\n");
        while ($e->getPrevious()) {
            $e = $e->getPrevious();
        }
        echo "step $name: ", code($e), ' ', substr(preg_replace('/\s+/', ' ', $e->getMessage()), 0, 300), "\n";
    }
}

/** Expects an error and shows its SQLSTATE. */
function refused(callable $work): void
{
    try {
        $work();
    } catch (Throwable $e) {
        show('refused', code($e));

        return;
    }
    show('not refused');
}
