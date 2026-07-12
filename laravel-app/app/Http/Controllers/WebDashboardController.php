<?php

namespace App\Http\Controllers;

use App\Models\Topic;
use App\Models\TopicAgent;
use App\Models\SubAgent;
use App\Models\ParentAgent;
use App\Models\ParentTopicSummary;
use App\Models\Task;
use App\Models\TaskLog;
use App\Models\SessionDelta;
use Illuminate\Http\Request;
use Inertia\Inertia;

class WebDashboardController extends Controller
{
    public function index()
    {
        $topics = Topic::all()->map(function ($topic) {
            $quickSummary = ParentTopicSummary::where('topic_id', $topic->id)->first();
            return [
                'id' => $topic->id,
                'title' => $topic->title,
                'description' => $topic->description,
                'directory_path' => $topic->directory_path,
                'status' => $topic->status,
                'quick_summary' => $quickSummary ? $quickSummary->quick_summary : 'No summary generated yet.',
                'updated_at' => $topic->updated_at,
            ];
        });

        // Global activity feed - recent task logs, status changes, etc.
        $recentTasks = Task::with(['topic', 'subAgent'])
            ->orderBy('updated_at', 'desc')
            ->limit(10)
            ->get();

        $parentAgent = ParentAgent::first();

        return Inertia::render('Dashboard/Overview', [
            'topics' => $topics,
            'recentTasks' => $recentTasks,
            'parentAgent' => $parentAgent,
        ]);
    }

    public function topicShow($id)
    {
        $topic = Topic::findOrFail($id);
        $topicAgent = TopicAgent::where('topic_id', $id)->first();
        $subAgents = $topicAgent ? SubAgent::where('topic_agent_id', $topicAgent->id)->get() : [];
        $tasks = Task::where('topic_id', $id)->with('subAgent')->orderBy('created_at', 'desc')->get();
        $sessionDeltas = $topicAgent ? SessionDelta::where('topic_agent_id', $topicAgent->id)
            ->orderBy('created_at', 'desc')
            ->limit(10)
            ->get() : [];

        return Inertia::render('Topics/Show', [
            'topic' => $topic,
            'topicAgent' => $topicAgent,
            'subAgents' => $subAgents,
            'tasks' => $tasks,
            'sessionDeltas' => $sessionDeltas,
        ]);
    }

    public function agentProfile($type, $id)
    {
        $agent = null;
        $metrics = [
            'total_tasks' => 0,
            'passed_tasks' => 0,
            'failed_tasks' => 0,
            'escalated_tasks' => 0,
            'pass_rate' => 0,
            'avg_retries' => 0,
        ];
        $tasks = [];

        if ($type === 'parent') {
            $agent = ParentAgent::findOrFail($id);
            $agent->name = 'Parent Management Agent';
        } elseif ($type === 'topic') {
            $agent = TopicAgent::with('topic')->findOrFail($id);
            $agent->name = 'Topic Management Agent (' . ($agent->topic ? $agent->topic->title : 'Unknown') . ')';
            
            $tasks = Task::where('topic_agent_id', $id)->orderBy('created_at', 'desc')->get();
        } elseif ($type === 'sub') {
            $agent = SubAgent::findOrFail($id);
            
            $tasks = Task::where('sub_agent_id', $id)->orderBy('created_at', 'desc')->get();
        } else {
            abort(404);
        }

        if (count($tasks) > 0) {
            $metrics['total_tasks'] = count($tasks);
            $metrics['passed_tasks'] = $tasks->where('status', 'passed')->count();
            $metrics['failed_tasks'] = $tasks->where('status', 'failed')->count();
            $metrics['escalated_tasks'] = $tasks->where('status', 'escalated')->count();
            $metrics['pass_rate'] = round(($metrics['passed_tasks'] / $metrics['total_tasks']) * 100, 1);
            $metrics['avg_retries'] = round($tasks->avg('retry_count'), 1);
        }

        return Inertia::render('Agents/Profile', [
            'agentType' => $type,
            'agent' => $agent,
            'metrics' => $metrics,
            'tasks' => $tasks,
            'availableTools' => \App\Models\AvailableTool::orderBy('name')->get(),
        ]);
    }

    public function taskShow($id)
    {
        $task = Task::with(['topic', 'topicAgent', 'subAgent', 'testCases', 'logs' => function($q) {
            $q->orderBy('created_at', 'asc');
        }])->findOrFail($id);

        return Inertia::render('Tasks/Show', [
            'task' => $task,
        ]);
    }

    public function topicCreate()
    {
        return Inertia::render('Topics/Create');
    }

    public function escalations()
    {
        $escalatedTasks = Task::where('status', 'escalated')
            ->with(['topic', 'subAgent', 'testCases', 'logs' => function($q) {
                $q->orderBy('created_at', 'asc');
            }])
            ->orderBy('updated_at', 'desc')
            ->get();

        return Inertia::render('Escalations/Index', [
            'escalatedTasks' => $escalatedTasks,
        ]);
    }

    public function settings()
    {
        return Inertia::render('Settings/Edit', [
            'keys' => [
                'nvidia_api_key' => env('NVIDIA_API_KEY', ''),
                'anthropic_api_key' => env('ANTHROPIC_API_KEY', ''),
                'openai_api_key' => env('OPENAI_API_KEY', ''),
                'gemini_api_key' => env('GEMINI_API_KEY', ''),
            ]
        ]);
    }

    public function updateSettings(Request $request)
    {
        $validated = $request->validate([
            'nvidia_api_key' => 'nullable|string',
            'anthropic_api_key' => 'nullable|string',
            'openai_api_key' => 'nullable|string',
            'gemini_api_key' => 'nullable|string',
        ]);

        $dataToUpdate = [
            'NVIDIA_API_KEY' => $validated['nvidia_api_key'] ?? '',
            'ANTHROPIC_API_KEY' => $validated['anthropic_api_key'] ?? '',
            'OPENAI_API_KEY' => $validated['openai_api_key'] ?? '',
            'GEMINI_API_KEY' => $validated['gemini_api_key'] ?? '',
        ];

        // Update Laravel app .env
        $this->updateEnvFile(base_path('.env'), $dataToUpdate);

        // Update Python agents .env
        $this->updateEnvFile(base_path('../python-agents/.env'), $dataToUpdate);

        return redirect()->route('settings.edit')->with('success', 'Provider credentials updated successfully.');
    }

    private function updateEnvFile($filePath, $data)
    {
        if (!file_exists($filePath)) {
            return;
        }

        $content = file_get_contents($filePath);

        foreach ($data as $key => $value) {
            // Check if key already exists in any form (e.g. KEY= or KEY="")
            if (preg_match("/^{$key}=/m", $content)) {
                $content = preg_replace("/^{$key}=.*/m", "{$key}=\"{$value}\"", $content);
            } else {
                $content .= "\n{$key}=\"{$value}\"";
            }
        }

        file_put_contents($filePath, $content);
    }
}
