<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class ParentTopicSummary extends Model
{
    use HasFactory, HasUuids;

    protected $fillable = [
        'parent_agent_id',
        'topic_id',
        'quick_summary',
        'last_synced_at',
    ];

    protected $casts = [
        'last_synced_at' => 'datetime',
    ];

    public function parentAgent(): BelongsTo
    {
        return $this->belongsTo(ParentAgent::class);
    }

    public function topic(): BelongsTo
    {
        return $this->belongsTo(Topic::class);
    }
}
