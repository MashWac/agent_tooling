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
        Schema::table('tasks', function (Blueprint $table) {
            $table->enum('recurrence_interval', ['none', 'daily', 'weekly', 'monthly'])->default('none')->after('status');
            $table->timestamp('scheduled_at')->nullable()->after('recurrence_interval');
            $table->boolean('notify_only')->default(false)->after('scheduled_at');
        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::table('tasks', function (Blueprint $table) {
            $table->dropColumn(['recurrence_interval', 'scheduled_at', 'notify_only']);
        });
    }
};
