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
        'topic_id',
        'topic_agent_id',
        'sub_agent_id',
        'title',
        'description',
        'status',
        'retry_count',
    ];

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
