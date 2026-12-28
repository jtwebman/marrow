<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Sample extends Model
{
    protected $guarded = [];

    public $timestamps = false;

    protected $casts = ['doc' => 'array', 'at' => 'immutable_datetime', 'wall' => 'immutable_datetime', 'day' => 'date:Y-m-d', 'price' => 'decimal:2'];

    protected $dateFormat = 'Y-m-d H:i:s.uP';
}
