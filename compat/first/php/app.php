<?php
require 'vendor/autoload.php';

use Doctrine\DBAL\DriverManager;
use Doctrine\ORM\EntityManager;
use Doctrine\ORM\Mapping as ORM;
use Doctrine\ORM\ORMSetup;
use Doctrine\ORM\Tools\SchemaTool;

#[ORM\Entity]
#[ORM\Table(name: 'notes_doctrine')]
class Note
{
    #[ORM\Id, ORM\GeneratedValue, ORM\Column]
    public int $id;
    #[ORM\Column(length: 80, unique: true)]
    public string $body = '';
    #[ORM\Column(type: 'datetimetz_immutable')]
    public DateTimeImmutable $made;
}

function told(string $library, string $step, callable $run): void
{
    try {
        echo "$library | $step | ", json_encode($run()), "\n";
    } catch (Throwable $e) {
        echo "$library | $step | fails: ", substr(preg_replace('/\s+/', ' ', $e->getMessage()), 0, 300), "\n";
    }
}

foreach (['pdo_pgsql' => 'Doctrine, PDO', 'pgsql' => 'Doctrine, pgsql'] as $driver => $lib) {
    $db = DriverManager::getConnection(['driver' => $driver, 'host' => getenv('PGHOST'), 'port' => (int) getenv('PGPORT'), 'user' => getenv('PGUSER'), 'password' => getenv('PGPASSWORD'), 'dbname' => getenv('PGDATABASE')]);
    $config = ORMSetup::createAttributeMetadataConfiguration([__DIR__], true);
    $config->enableNativeLazyObjects(true);
    $em = new EntityManager($db, $config);
    $tool = new SchemaTool($em);
    $classes = [$em->getClassMetadata(Note::class)];
    told($lib, 'connect', fn () => $db->fetchOne('select 1'));
    told($lib, 'make a table', fn () => $tool->createSchema($classes));
    told($lib, 'insert', function () use ($em) {
        $n = new Note();
        $n->body = 'one';
        $n->made = new DateTimeImmutable();
        $em->persist($n);
        $em->flush();
        $em->clear();
        return $n->id;
    });
    told($lib, 'read', fn () => array_map(fn ($n) => [$n->id, $n->body, $n->made->format('Y') > 2000], $em->getRepository(Note::class)->findBy(['body' => 'one'])));
    told($lib, 'list the tables', fn () => [$tool->getUpdateSchemaSql($classes), array_map(fn ($c) => $c->getName(), array_values($db->createSchemaManager()->introspectTable('notes_doctrine')->getColumns()))]);
    told($lib, 'drop', fn () => $tool->dropSchema($classes));
}
