<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;

class ParentAgent extends Model
{
    use HasFactory, HasUuids;

    protected $table = 'parent_agent';

    protected $fillable = [
        'model',
        'provider',
        'soul',
        'identity',
        'personality',
    ];
}
