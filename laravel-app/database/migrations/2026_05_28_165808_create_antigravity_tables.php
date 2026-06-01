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
        Schema::create('topics', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->string('title');
            $table->text('description')->nullable();
            $table->string('directory_path')->nullable();
            $table->string('status')->default('active');
            $table->timestamps();
        });

        Schema::create('topic_agents', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->uuid('topic_id');
            $table->string('model');
            $table->string('provider');
            $table->text('soul')->nullable();
            $table->text('identity')->nullable();
            $table->text('personality')->nullable();
            $table->text('detailed_summary')->nullable(); // <=5000 chars enforced in code
            $table->timestamps();

            $table->foreign('topic_id')->references('id')->on('topics')->onDelete('cascade');
        });

        Schema::create('parent_agent', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->string('model');
            $table->string('provider');
            $table->text('soul')->nullable();
            $table->text('identity')->nullable();
            $table->text('personality')->nullable();
            $table->timestamps();
        });

        Schema::create('parent_topic_summaries', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->uuid('parent_agent_id');
            $table->uuid('topic_id');
            $table->text('quick_summary')->nullable();
            $table->timestamp('last_synced_at')->nullable();
            $table->timestamps();

            $table->foreign('parent_agent_id')->references('id')->on('parent_agent')->onDelete('cascade');
            $table->foreign('topic_id')->references('id')->on('topics')->onDelete('cascade');
        });

        Schema::create('sub_agents', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->uuid('topic_agent_id');
            $table->string('name');
            $table->string('model');
            $table->string('provider');
            $table->text('soul')->nullable();
            $table->text('identity')->nullable();
            $table->text('personality')->nullable();
            $table->json('skills')->nullable();
            $table->json('tools')->nullable();
            $table->timestamps();

            $table->foreign('topic_agent_id')->references('id')->on('topic_agents')->onDelete('cascade');
        });

        Schema::create('tasks', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->uuid('topic_id');
            $table->uuid('topic_agent_id');
            $table->uuid('sub_agent_id')->nullable();
            $table->string('title');
            $table->text('description');
            $table->enum('status', ['pending', 'in_progress', 'passed', 'failed', 'escalated'])->default('pending');
            $table->integer('retry_count')->default(0);
            $table->timestamps();

            $table->foreign('topic_id')->references('id')->on('topics')->onDelete('cascade');
            $table->foreign('topic_agent_id')->references('id')->on('topic_agents')->onDelete('cascade');
            $table->foreign('sub_agent_id')->references('id')->on('sub_agents')->onDelete('set null');
        });

        Schema::create('task_test_cases', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->uuid('task_id');
            $table->text('description');
            $table->text('expected_output');
            $table->enum('result', ['pass', 'fail', 'pending'])->default('pending');
            $table->text('failure_reason')->nullable();
            $table->timestamps();

            $table->foreign('task_id')->references('id')->on('tasks')->onDelete('cascade');
        });

        Schema::create('task_logs', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->uuid('task_id');
            $table->string('agent_type');
            $table->string('agent_id');
            $table->text('message');
            $table->timestamps();

            $table->foreign('task_id')->references('id')->on('tasks')->onDelete('cascade');
        });

        Schema::create('session_deltas', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->uuid('topic_agent_id');
            $table->integer('session_number');
            $table->text('changes_summary');
            $table->timestamps();

            $table->foreign('topic_agent_id')->references('id')->on('topic_agents')->onDelete('cascade');
        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::dropIfExists('session_deltas');
        Schema::dropIfExists('task_logs');
        Schema::dropIfExists('task_test_cases');
        Schema::dropIfExists('tasks');
        Schema::dropIfExists('sub_agents');
        Schema::dropIfExists('parent_topic_summaries');
        Schema::dropIfExists('parent_agent');
        Schema::dropIfExists('topic_agents');
        Schema::dropIfExists('topics');
    }
};
