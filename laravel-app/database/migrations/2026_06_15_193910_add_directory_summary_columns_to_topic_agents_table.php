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
        Schema::table('topic_agents', function (Blueprint $table) {
            $table->text('directory_summary')->nullable();
            $table->timestamp('directory_summary_updated_at')->nullable();
        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::table('topic_agents', function (Blueprint $table) {
            $table->dropColumn(['directory_summary', 'directory_summary_updated_at']);
        });
    }
};
