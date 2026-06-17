<?php

use Illuminate\Foundation\Inspiring;
use Illuminate\Support\Facades\Artisan;

Artisan::command('inspire', function () {
    $this->comment(Inspiring::quote());
})->purpose('Display an inspiring quote');

\Illuminate\Support\Facades\Schedule::call(function () {
    $tasks = \App\Models\Task::where('status', 'pending')
        ->whereNotNull('scheduled_at')
        ->where('scheduled_at', '<=', now())
        ->get();

    foreach ($tasks as $task) {
        if ($task->notify_only) {
            $task->update(['status' => 'escalated']);
        } else {
            try {
                $pythonApiUrl = env('PYTHON_AGENT_API', 'http://localhost:8001');
                $taskData = [
                    'id' => $task->id,
                    'title' => $task->title,
                    'description' => $task->description,
                    'status' => $task->status,
                    'retry_count' => $task->retry_count,
                    'parent_task_id' => $task->parent_task_id,
                    'checkpoint_index' => $task->checkpoint_index,
                    'checkpoint_data' => $task->checkpoint_data,
                ];

                if ($task->sub_agent_id) {
                    \Illuminate\Support\Facades\Http::post("{$pythonApiUrl}/agent/tasks/dispatch", [
                        'sub_agent_id' => $task->sub_agent_id,
                        'task' => $taskData
                    ]);
                } else {
                    \Illuminate\Support\Facades\Http::post("{$pythonApiUrl}/agent/topics/dispatch", [
                        'topic_agent_id' => $task->topic_agent_id,
                        'topic_id' => $task->topic_id,
                        'task' => $taskData
                    ]);
                }
            } catch (\Exception $e) {
                \Illuminate\Support\Facades\Log::warning("Could not dispatch scheduled task {$task->id}: " . $e->getMessage());
            }
        }
    }
})->everyMinute();
