<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;

class SubAgent extends Model
{
    use HasFactory, HasUuids;

    protected $fillable = [
        'topic_agent_id',
        'name',
        'model',
        'provider',
        'soul',
        'identity',
        'personality',
        'skills',
        'tools',
    ];

    protected $casts = [
        'skills' => 'array',
        'tools' => 'array',
    ];

    public function topicAgent(): BelongsTo
    {
        return $this->belongsTo(TopicAgent::class);
    }

    public function tasks(): HasMany
    {
        return $this->hasMany(Task::class);
    }
}
