<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;

class Task extends Model
{
    use HasFactory, HasUuids;

    protected $fillable = [
        'parent_task_id',
        'topic_id',
        'topic_agent_id',
        'sub_agent_id',
        'title',
        'description',
        'status',
        'retry_count',
        'checkpoint_index',
        'checkpoint_data',
        'recurrence_interval',
        'scheduled_at',
        'notify_only',
    ];

    protected $casts = [
        'scheduled_at' => 'datetime',
        'notify_only' => 'boolean',
    ];

    public function parentTask(): BelongsTo
    {
        return $this->belongsTo(Task::class, 'parent_task_id');
    }

    public function childTasks(): HasMany
    {
        return $this->hasMany(Task::class, 'parent_task_id');
    }

    public function topic(): BelongsTo
    {
        return $this->belongsTo(Topic::class);
    }

    public function topicAgent(): BelongsTo
    {
        return $this->belongsTo(TopicAgent::class);
    }

    public function subAgent(): BelongsTo
    {
        return $this->belongsTo(SubAgent::class);
    }

    public function testCases(): HasMany
    {
        return $this->hasMany(TaskTestCase::class);
    }

    public function logs(): HasMany
    {
        return $this->hasMany(TaskLog::class);
    }
}
