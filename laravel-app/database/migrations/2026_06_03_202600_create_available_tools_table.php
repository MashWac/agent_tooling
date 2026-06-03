<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    /**
     * Run the migrations.
     */
    public function up(): void
    {
        Schema::create('available_tools', function (Blueprint $table) {
            $table->id();
            $table->string('name')->unique();
            $table->timestamps();
        });

        $initialTools = [
            'read_file',
            'write_file',
            'replace_file_content',
            'run_command',
            'list_dir',
            'grep_search',
            'web_search'
        ];

        foreach ($initialTools as $tool) {
            \Illuminate\Support\Facades\DB::table('available_tools')->insert([
                'name' => $tool,
                'created_at' => now(),
                'updated_at' => now(),
            ]);
        }
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::dropIfExists('available_tools');
    }
};
