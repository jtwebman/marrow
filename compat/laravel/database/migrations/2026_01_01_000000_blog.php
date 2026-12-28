<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('users', function (Blueprint $table) {
            $table->id();
            $table->string('email', 200)->unique();
            $table->text('name');
            $table->integer('score')->default(0);
            $table->timestampsTz();
        });
        Schema::create('posts', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->index()->constrained()->cascadeOnDelete();
            $table->text('title');
            $table->text('body')->default('');
            $table->integer('views')->default(0);
            $table->boolean('published')->default(false);
            $table->timestampsTz();
        });
        Schema::create('tags', function (Blueprint $table) {
            $table->id();
            $table->text('name')->unique();
        });
        Schema::create('post_tags', function (Blueprint $table) {
            $table->foreignId('post_id')->constrained()->cascadeOnDelete();
            $table->foreignId('tag_id')->constrained()->cascadeOnDelete();
            $table->primary(['post_id', 'tag_id']);
        });
        Schema::create('comments', function (Blueprint $table) {
            $table->id();
            $table->foreignId('post_id')->constrained()->cascadeOnDelete();
            $table->foreignId('user_id')->constrained();
            $table->text('body');
            $table->timestampsTz();
        });
        Schema::create('samples', function (Blueprint $table) {
            $table->integer('id')->primary();
            $table->uuid('token')->nullable();
            $table->date('day')->nullable();
            $table->timestampTz('at', 6)->nullable();
            $table->timestamp('wall', 6)->nullable();
            $table->decimal('price', 10, 2)->nullable();
            $table->double('ratio')->nullable();
            $table->bigInteger('big')->nullable();
            $table->boolean('flag')->nullable();
            $table->jsonb('doc')->nullable();
            $table->rawColumn('words', 'text[]')->nullable();
            $table->rawColumn('numbers', 'int[]')->nullable();
        });
        // Laravel's "enum" is a text with a check.
        Schema::create('tickets', function (Blueprint $table) {
            $table->integer('id')->primary();
            $table->text('title');
            $table->enum('state', ['open', 'closed'])->default('open');
        });
    }

    public function down(): void
    {
        foreach (['tickets', 'samples', 'comments', 'post_tags', 'tags', 'posts', 'users'] as $table) {
            Schema::dropIfExists($table);
        }
    }
};
