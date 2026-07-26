<?php

namespace App\Http\Controllers;

abstract class Controller
{
    protected function ensureDirectoryPermissions($path)
    {
        if (!empty($path)) {
            if (!file_exists($path)) {
                @mkdir($path, 02775, true);
            }
            @chgrp($path, 'agentic-group');
            @chmod($path, 02775);
        }
    }
}
