<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class SessionDelta extends Model
{
    use HasFactory, HasUuids;

    protected $fillable = [
        'topic_agent_id',
        'session_number',
        'changes_summary',
    ];

    public function topicAgent(): BelongsTo
    {
        return $this->belongsTo(TopicAgent::class);
    }
}
