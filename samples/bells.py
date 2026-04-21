from datetime import time

from app.db import Bell
from app.services import BellsDB

periods = [
    {
        'number': 0,
        'begin_time': time(7, 25),
        'end_time': time(8, 10),
        'shorten_begin_time': time(7, 25),
        'shorten_end_time': time(7, 55)
    },
    {
        'number': 1,
        'begin_time': time(8, 15),
        'end_time': time(9, 0),
        'shorten_begin_time': time(8, 0),
        'shorten_end_time': time(8, 30)
    },
    {
        'number': 2,
        'begin_time': time(9, 10),
        'end_time': time(9, 55),
        'shorten_begin_time': time(8, 40),
        'shorten_end_time': time(9, 10)
    },
    {
        'number': 3,
        'begin_time': time(10, 5),
        'end_time': time(10, 50),
        'shorten_begin_time': time(9, 20),
        'shorten_end_time': time(9, 50)
    },
    {
        'number': 4,
        'begin_time': time(11, 5),
        'end_time': time(11, 50),
        'shorten_begin_time': time(10, 5),
        'shorten_end_time': time(10, 35)
    },
    {
        'number': 5,
        'begin_time': time(12, 0),
        'end_time': time(12, 45),
        'shorten_begin_time': time(10, 45),
        'shorten_end_time': time(11, 15)
    },
    {
        'number': 6,
        'begin_time': time(12, 55),
        'end_time': time(13, 40),
        'shorten_begin_time': time(11, 25),
        'shorten_end_time': time(11, 55)
    },
    {
        'number': 7,
        'begin_time': time(13, 50),
        'end_time': time(14, 35),
        'shorten_begin_time': time(12, 5),
        'shorten_end_time': time(12, 35)
    },
    {
        'number': 8,
        'begin_time': time(14, 40),
        'end_time': time(15, 25),
        'shorten_begin_time': time(12, 40),
        'shorten_end_time': time(13, 10)
    },
    {
        'number': 9,
        'begin_time': time(15, 30),
        'end_time': time(16, 15),
        'shorten_begin_time': time(13, 15),
        'shorten_end_time': time(13, 45)
    },
    {
        'number': 10,
        'begin_time': time(16, 15),
        'end_time': time(17, 0),
        'shorten_begin_time': time(13, 45),
        'shorten_end_time': time(14, 15)
    },
]

async def setup_bells():
    bells = await BellsDB.get_bells()
    if bells:
        return # Bells are already added
    
    for bell in periods:
        new_bell = Bell(
            number=bell['number'],
            start_time=bell['begin_time'],
            end_time=bell['end_time'],
            shorten_start_time=bell.get('shorten_begin_time'),
            shorten_end_time=bell.get('shorten_end_time')
        )
        await BellsDB.add_bell(new_bell)
        
    
