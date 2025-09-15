import datetime
import math
from typing import List, Union

from bson.objectid import ObjectId

import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def generate_28_plus_schedule(no_of_players):
    first_rounds = {
        28: [
            [
                22,
                23,
                1,
                14,
                5,
                7,
                8,
                17,
                9,
                12,
                4,
                11,
                21,
                25,
                10,
                18,
                19,
                24,
                3,
                15,
                20,
                26,
                6,
                16,
                2,
                13,
                27,
                0,
            ]
        ],
        32: [
            [
                24,
                25,
                31,
                0,
                9,
                11,
                28,
                5,
                10,
                13,
                22,
                26,
                7,
                12,
                2,
                15,
                21,
                27,
                20,
                29,
                23,
                30,
                8,
                19,
                4,
                14,
                3,
                17,
                6,
                18,
                1,
                16,
            ]
        ],
        36: [
            [
                26,
                27,
                11,
                22,
                29,
                31,
                3,
                19,
                9,
                12,
                6,
                20,
                10,
                14,
                23,
                30,
                28,
                33,
                4,
                16,
                7,
                13,
                8,
                21,
                24,
                32,
                25,
                34,
                5,
                15,
                1,
                18,
                2,
                17,
                35,
                0,
            ]
        ],
        40: [
            [
                33,
                34,
                5,
                17,
                29,
                31,
                11,
                24,
                12,
                15,
                26,
                36,
                9,
                13,
                6,
                22,
                27,
                32,
                28,
                35,
                10,
                16,
                4,
                18,
                30,
                38,
                3,
                21,
                37,
                7,
                8,
                23,
                14,
                25,
                1,
                20,
                2,
                19,
                39,
                0,
            ]
        ],
        44: [
            [
                9,
                10,
                5,
                19,
                33,
                35,
                4,
                20,
                12,
                15,
                1,
                22,
                13,
                17,
                30,
                38,
                32,
                37,
                11,
                26,
                36,
                42,
                34,
                41,
                31,
                40,
                16,
                28,
                29,
                39,
                2,
                21,
                7,
                18,
                14,
                27,
                8,
                25,
                6,
                24,
                3,
                23,
                43,
                0,
            ]
        ],
        48: [
            [
                35,
                36,
                19,
                31,
                37,
                39,
                4,
                22,
                12,
                15,
                5,
                21,
                13,
                17,
                2,
                23,
                40,
                45,
                32,
                43,
                38,
                44,
                10,
                18,
                34,
                41,
                16,
                30,
                33,
                42,
                11,
                28,
                46,
                9,
                8,
                27,
                7,
                20,
                47,
                0,
                14,
                29,
                6,
                26,
                3,
                25,
                1,
                24,
            ]
        ],
    }
    players = first_rounds[no_of_players]
    n = len(players[0])
    prev_match = players[0]
    players.pop(0)

    for _ in range(n - 1):
        match = []
        for num in prev_match:
            if num == 0:
                idx = 0
            elif num == 1:
                idx = n - 1
            else:
                idx = (num - 1) % n
            match.append(idx)
        # _round = [[prev_match[i], prev_match[i+1], prev_match[i+2], prev_match[i+3]] for i in range(0, len(prev_match), 4)]
        for i in range(0, len(prev_match), 4):
            players.append(
                [prev_match[i], prev_match[i + 1], prev_match[i + 2], prev_match[i + 3]]
            )
        prev_match = match
    return players


async def americano(players):
    """
    Create single player matches according to the rules of americano matchmaking.
    Args:
        players: List of player ids taken from activity_records["players"]
    Returns:
        matches: List of matches
    """

    number_of_players = len(players)
    match_per_round = number_of_players / 4
    player_idxs = []
    if number_of_players == 4:
        player_idxs = [[0, 1, 2, 3], [1, 2, 3, 0], [2, 0, 1, 3]]
    elif number_of_players == 8:
        player_idxs = [
            [0, 1, 2, 3],
            [4, 5, 6, 7],
            [0, 2, 4, 6],
            [1, 3, 5, 7],
            [1, 2, 5, 6],
            [0, 3, 4, 7],
            [0, 4, 1, 5],
            [2, 6, 3, 7],
            [1, 4, 3, 6],
            [0, 5, 2, 7],
            [1, 7, 2, 4],
            [0, 6, 3, 5],
            [2, 5, 3, 4],
            [0, 7, 1, 6],
        ]
    elif number_of_players == 12:
        player_idxs = [
            [4, 6, 8, 9],
            [0, 11, 1, 7],
            [2, 5, 3, 10],
            [3, 11, 4, 10],
            [5, 8, 2, 6],
            [7, 9, 0, 1],
            [0, 8, 5, 9],
            [1, 10, 3, 4],
            [6, 11, 2, 7],
            [2, 4, 6, 7],
            [9, 11, 5, 10],
            [0, 3, 1, 8],
            [1, 11, 2, 8],
            [3, 6, 0, 4],
            [5, 7, 9, 10],
            [6, 9, 3, 7],
            [8, 10, 1, 2],
            [4, 11, 0, 5],
            [0, 2, 4, 5],
            [7, 11, 3, 8],
            [1, 9, 6, 10],
            [10, 11, 0, 6],
            [1, 4, 2, 9],
            [3, 5, 7, 8],
            [4, 7, 1, 5],
            [6, 8, 0, 10],
            [2, 11, 3, 9],
            [0, 9, 2, 3],
            [5, 11, 1, 6],
            [7, 10, 4, 8],
            [8, 11, 4, 9],
            [2, 10, 0, 7],
            [1, 3, 5, 6],
        ]
    elif number_of_players == 16:
        player_idxs = [
            [3, 8, 5, 1],
            [11, 0, 2, 6],
            [10, 14, 12, 7],
            [13, 9, 4, 15],
            [0, 9, 13, 11],
            [3, 10, 14, 8],
            [15, 6, 2, 4],
            [12, 5, 1, 7],
            [4, 7, 1, 2],
            [5, 6, 15, 12],
            [13, 14, 8, 11],
            [3, 0, 9, 10],
            [15, 9, 10, 12],
            [2, 11, 8, 1],
            [3, 5, 6, 0],
            [14, 7, 4, 13],
            [3, 14, 7, 5],
            [4, 6, 0, 13],
            [9, 11, 2, 15],
            [1, 12, 10, 8],
            [6, 12, 1, 4],
            [3, 9, 11, 14],
            [8, 13, 0, 10],
            [2, 7, 5, 15],
            [10, 15, 5, 0],
            [7, 13, 8, 2],
            [1, 11, 14, 4],
            [3, 6, 12, 9],
            [8, 12, 2, 9],
            [0, 4, 14, 5],
            [3, 7, 13, 6],
            [11, 15, 10, 1],
            [3, 11, 15, 7],
            [10, 13, 6, 1],
            [12, 4, 0, 8],
            [5, 2, 9, 14],
            [13, 2, 5, 10],
            [3, 12, 4, 11],
            [14, 1, 6, 9],
            [0, 15, 7, 8],
            [9, 8, 7, 6],
            [15, 1, 14, 0],
            [5, 4, 11, 10],
            [3, 13, 2, 12],
            [14, 2, 12, 0],
            [6, 10, 11, 7],
            [3, 15, 1, 13],
            [4, 8, 9, 5],
            [3, 4, 8, 15],
            [9, 1, 13, 5],
            [2, 10, 6, 14],
            [7, 0, 12, 11],
            [1, 0, 7, 9],
            [3, 2, 10, 4],
            [11, 5, 13, 12],
            [6, 8, 15, 14],
            [12, 14, 15, 13],
            [8, 5, 11, 6],
            [7, 10, 4, 9],
            [3, 1, 0, 2],
        ]
    elif number_of_players == 20:
        player_idxs = [
            [11, 5, 0, 19],
            [1, 2, 16, 14],
            [3, 13, 4, 7],
            [6, 18, 17, 9],
            [8, 12, 10, 15],
            [17, 12, 14, 10],
            [5, 15, 6, 9],
            [8, 1, 0, 11],
            [19, 2, 7, 13],
            [3, 4, 18, 16],
            [18, 1, 6, 5],
            [10, 3, 2, 13],
            [19, 4, 9, 15],
            [12, 16, 14, 0],
            [7, 17, 8, 11],
            [9, 0, 10, 13],
            [19, 6, 11, 17],
            [14, 18, 16, 2],
            [7, 8, 3, 1],
            [12, 5, 4, 15],
            [6, 17, 14, 7],
            [16, 1, 18, 4],
            [9, 10, 5, 3],
            [11, 2, 12, 15],
            [19, 8, 13, 0],
            [15, 2, 19, 10],
            [11, 12, 7, 5],
            [13, 4, 14, 17],
            [16, 9, 8, 0],
            [18, 3, 1, 6],
            [1, 5, 3, 8],
            [15, 6, 16, 0],
            [18, 11, 10, 2],
            [19, 12, 17, 4],
            [13, 14, 9, 7],
            [11, 9, 15, 16],
            [1, 13, 12, 4],
            [19, 14, 0, 6],
            [3, 7, 5, 10],
            [17, 8, 18, 2],
            [4, 1, 10, 0],
            [19, 16, 2, 8],
            [5, 9, 7, 12],
            [17, 18, 13, 11],
            [3, 15, 14, 6],
            [8, 16, 17, 5],
            [7, 11, 9, 14],
            [0, 1, 15, 13],
            [2, 12, 3, 6],
            [19, 18, 4, 10],
            [6, 12, 19, 1],
            [2, 3, 17, 15],
            [4, 14, 5, 8],
            [7, 0, 18, 10],
            [9, 13, 11, 16],
            [11, 15, 13, 18],
            [6, 16, 7, 10],
            [9, 2, 1, 12],
            [19, 3, 8, 14],
            [4, 5, 0, 17],
            [6, 7, 2, 0],
            [11, 4, 3, 14],
            [19, 5, 10, 16],
            [13, 17, 15, 1],
            [8, 18, 9, 12],
            [10, 1, 11, 14],
            [19, 7, 12, 18],
            [15, 0, 17, 3],
            [8, 9, 4, 2],
            [13, 6, 5, 16],
            [7, 18, 15, 8],
            [17, 2, 0, 5],
            [10, 11, 6, 4],
            [12, 3, 13, 16],
            [19, 9, 14, 1],
            [16, 3, 19, 11],
            [12, 13, 8, 6],
            [14, 5, 15, 18],
            [17, 10, 9, 1],
            [0, 4, 2, 7],
            [6, 2, 9, 4],
            [16, 7, 17, 1],
            [0, 12, 11, 3],
            [19, 13, 18, 5],
            [15, 14, 10, 8],
            [16, 17, 12, 10],
            [2, 14, 13, 5],
            [19, 15, 1, 7],
            [4, 8, 6, 11],
            [18, 9, 0, 3],
            [5, 2, 11, 1],
            [19, 17, 9, 3],
            [6, 10, 8, 13],
            [18, 0, 14, 12],
            [4, 16, 15, 7],
        ]
    elif number_of_players == 24:
        player_idxs = [
            [20, 5, 12, 3],
            [7, 17, 10, 16],
            [22, 9, 0, 15],
            [21, 19, 4, 11],
            [1, 8, 23, 14],
            [13, 18, 6, 2],
            [15, 17, 4, 13],
            [3, 5, 22, 8],
            [6, 21, 7, 23],
            [12, 0, 2, 1],
            [10, 19, 20, 18],
            [11, 14, 16, 9],
            [11, 10, 2, 0],
            [9, 23, 15, 19],
            [12, 18, 8, 14],
            [3, 7, 4, 20],
            [22, 6, 16, 13],
            [17, 21, 1, 5],
            [20, 21, 19, 16],
            [4, 6, 14, 2],
            [0, 13, 7, 1],
            [18, 8, 17, 23],
            [12, 5, 11, 9],
            [10, 22, 3, 15],
            [8, 9, 22, 7],
            [17, 10, 0, 20],
            [5, 11, 4, 16],
            [21, 15, 1, 6],
            [18, 3, 13, 14],
            [12, 2, 23, 19],
            [1, 18, 17, 4],
            [12, 8, 16, 21],
            [6, 20, 14, 22],
            [13, 10, 19, 11],
            [2, 23, 7, 15],
            [5, 0, 3, 9],
            [15, 6, 12, 11],
            [2, 18, 0, 19],
            [3, 17, 21, 23],
            [7, 4, 14, 5],
            [22, 1, 10, 9],
            [8, 16, 13, 20],
            [5, 8, 21, 18],
            [11, 15, 3, 1],
            [13, 7, 2, 9],
            [12, 23, 20, 22],
            [0, 4, 6, 16],
            [10, 14, 19, 17],
            [14, 0, 20, 23],
            [17, 9, 21, 4],
            [12, 16, 1, 10],
            [11, 2, 5, 6],
            [3, 13, 8, 19],
            [18, 7, 22, 15],
            [6, 7, 4, 19],
            [5, 13, 10, 20],
            [23, 8, 2, 22],
            [16, 1, 18, 9],
            [12, 15, 14, 17],
            [0, 3, 11, 21],
            [3, 2, 1, 17],
            [18, 0, 23, 6],
            [15, 14, 5, 19],
            [7, 21, 22, 13],
            [16, 11, 8, 10],
            [12, 20, 9, 4],
            [5, 18, 16, 22],
            [12, 1, 19, 7],
            [13, 6, 10, 3],
            [8, 0, 4, 14],
            [20, 9, 2, 21],
            [15, 23, 11, 17],
            [13, 21, 14, 12],
            [20, 16, 23, 4],
            [11, 18, 7, 9],
            [2, 5, 15, 10],
            [3, 22, 17, 0],
            [1, 19, 8, 6],
            [1, 15, 16, 7],
            [14, 21, 11, 22],
            [8, 2, 20, 17],
            [12, 9, 6, 3],
            [23, 5, 13, 19],
            [0, 10, 4, 18],
            [6, 9, 10, 23],
            [18, 17, 7, 5],
            [14, 20, 15, 13],
            [12, 19, 22, 0],
            [11, 8, 1, 4],
            [16, 2, 3, 21],
            [2, 13, 4, 5],
            [15, 8, 0, 6],
            [9, 1, 20, 3],
            [19, 22, 16, 17],
            [12, 21, 10, 18],
            [23, 11, 14, 7],
            [11, 20, 22, 18],
            [16, 23, 9, 13],
            [21, 10, 15, 4],
            [2, 7, 3, 8],
            [19, 14, 1, 0],
            [12, 6, 17, 5],
            [19, 3, 15, 16],
            [12, 22, 4, 2],
            [8, 13, 0, 11],
            [1, 23, 5, 10],
            [6, 17, 20, 7],
            [21, 9, 14, 18],
            [7, 8, 12, 10],
            [6, 19, 9, 5],
            [14, 16, 2, 17],
            [20, 15, 21, 0],
            [11, 3, 18, 23],
            [22, 4, 1, 13],
            [22, 21, 19, 2],
            [10, 7, 14, 3],
            [1, 20, 6, 18],
            [12, 17, 13, 11],
            [9, 15, 8, 4],
            [23, 0, 5, 16],
            [0, 9, 13, 17],
            [16, 18, 2, 15],
            [12, 4, 3, 23],
            [10, 6, 21, 8],
            [14, 1, 22, 5],
            [19, 20, 11, 7],
            [20, 8, 5, 15],
            [21, 1, 23, 13],
            [17, 22, 6, 11],
            [4, 3, 19, 18],
            [12, 7, 0, 16],
            [9, 14, 10, 2],
            [3, 16, 14, 6],
            [19, 9, 17, 8],
            [7, 0, 21, 5],
            [20, 2, 11, 1],
            [4, 10, 22, 23],
            [12, 13, 18, 15],
        ]

    # elif number_of_players == 28:
    #     player_idxs = [
    #         [22, 23, 1, 14],
    #         [1, 3, 4, 13],
    #         [6, 9, 1, 8],
    #         [12, 16, 1, 9],
    #         [17, 22, 1, 13],
    #         [15, 21, 1, 11],
    #         [2, 13, 27, 0],
    #         [9, 10, 1, 15],
    #         [5, 7, 8, 17],
    #         [9, 12, 4, 11],
    #         [21, 25, 10, 18],
    #         [19, 24, 3, 15],
    #         [20, 26, 6, 16],
    #         [1, 12, 0, 26],
    #         [21, 22, 13, 27],
    #         [4, 6, 7, 16],
    #         [8, 11, 3, 10],
    #         [20, 24, 9, 17],
    #         [18, 23, 2, 14],
    #         [19, 25, 5, 15],
    #         [11, 27, 0, 25],
    #         [20, 21, 12, 26],
    #         [3, 5, 6, 15],
    #         [7, 10, 2, 9],
    #         [19, 23, 8, 16],
    #         [9, 14, 5, 20],
    #         [18, 24, 4, 14],
    #         [10, 26, 0, 24],
    #         [19, 20, 11, 25],
    #         [2, 4, 5, 14],
    #         [1, 4, 3, 23],
    #         [18, 22, 7, 15],
    #         [16, 21, 12, 27],
    #         [17, 23, 3, 13],
    #         [9, 25, 0, 23],
    #         [18, 19, 10, 24],
    #         [1, 26, 2, 11],
    #         [5, 8, 7, 27],
    #         [17, 21, 6, 14],
    #         [15, 20, 11, 26],
    #         [16, 22, 2, 12],
    #         [8, 24, 0, 22],
    #         [17, 18, 9, 23],
    #         [2, 27, 3, 12],
    #         [4, 7, 6, 26],
    #         [16, 20, 5, 13],
    #         [14, 19, 10, 25],
    #         [9, 15, 5, 22],
    #         [7, 23, 0, 21],
    #         [16, 17, 8, 22],
    #         [25, 27, 1, 10],
    #         [3, 6, 5, 25],
    #         [15, 19, 4, 12],
    #         [13, 18, 9, 24],
    #         [14, 20, 10, 27],
    #         [6, 22, 0, 20],
    #         [15, 16, 7, 21],
    #         [16, 18, 1, 19],
    #         [2, 5, 4, 24],
    #         [14, 18, 3, 11],
    #         [12, 17, 8, 23],
    #         [13, 19, 9, 26],
    #         [5, 21, 0, 19],
    #         [14, 15, 6, 20],
    #         [24, 26, 9, 27],
    #         [2, 26, 1, 21],
    #         [13, 17, 2, 10],
    #         [11, 16, 7, 22],
    #         [12, 18, 8, 25],
    #         [4, 20, 0, 18],
    #         [13, 14, 5, 19],
    #         [23, 25, 8, 26],
    #         [3, 27, 2, 22],
    #         [11, 15, 27, 8],
    #         [10, 15, 6, 21],
    #         [11, 17, 7, 24],
    #         [3, 19, 0, 17],
    #         [12, 13, 4, 18],
    #         [22, 24, 7, 25],
    #         [1, 25, 20, 27],
    #         [8, 12, 5, 24],
    #         [13, 8, 4, 19],
    #         [10, 16, 6, 23],
    #         [2, 18, 0, 16],
    #         [11, 12, 3, 17],
    #         [21, 23, 6, 24],
    #         [10, 13, 5, 12],
    #         [10, 14, 7, 26],
    #         [5, 10, 1, 16],
    #         [8, 14, 21, 4],
    #         [1, 17, 0, 15],
    #         [10, 11, 2, 16],
    #         [20, 22, 5, 23],
    #         [24, 27, 19, 26],
    #         [9, 13, 6, 25],
    #         [7, 12, 3, 18],
    #         [5, 11, 1, 18],
    #         [16, 27, 0, 14],
    #         [1, 2, 7, 20],
    #         [19, 21, 4, 22],
    #         [23, 26, 18, 25],
    #         [6, 10, 22, 3],
    #         [6, 11, 2, 17],
    #         [7, 13, 3, 20],
    #         [15, 26, 0, 13],
    #         [8, 9, 14, 27],
    #         [18, 20, 3, 21],
    #         [22, 25, 17, 24],
    #         [7, 11, 23, 4],
    #         [1, 6, 12, 24],
    #         [6, 12, 2, 19],
    #         [14, 25, 0, 12],
    #         [7, 8, 13, 26],
    #         [17, 19, 2, 20],
    #         [21, 24, 16, 23],
    #         [4, 8, 1, 20],
    #         [4, 9, 15, 27],
    #         [1, 7, 14, 24],
    #         [13, 24, 0, 11],
    #         [6, 7, 12, 25],
    #         [6, 8, 9, 18],
    #         [20, 23, 15, 22],
    #         [5, 9, 2, 21],
    #         [3, 8, 14, 26],
    #         [4, 10, 17, 27],
    #         [12, 23, 0, 10],
    #         [5, 6, 11, 24],
    #         [15, 17, 18, 27],
    #         [19, 22, 14, 21],
    #         [1, 5, 17, 25],
    #         [2, 7, 13, 25],
    #         [3, 9, 16, 26],
    #         [11, 22, 0, 9],
    #         [4, 5, 10, 23],
    #         [14, 16, 17, 26],
    #         [18, 21, 13, 20],
    #         [3, 7, 19, 27],
    #         [1, 23, 7, 19],
    #         [2, 8, 15, 25],
    #         [10, 21, 0, 8],
    #         [3, 4, 9, 22],
    #         [13, 15, 16, 25],
    #         [17, 20, 12, 19],
    #         [2, 6, 18, 26],
    #         [5, 27, 11, 23],
    #         [1, 22, 8, 18],
    #         [9, 20, 0, 7],
    #         [2, 3, 8, 21],
    #         [12, 14, 15, 24],
    #         [16, 19, 11, 18],
    #         [1, 24, 13, 21],
    #         [4, 26, 10, 22],
    #         [6, 27, 13, 23],
    #         [8, 19, 0, 6],
    #         [1, 27, 6, 19],
    #         [11, 13, 14, 23],
    #         [15, 18, 10, 17],
    #         [4, 27, 16, 24],
    #         [3, 25, 9, 21],
    #         [5, 26, 12, 22],
    #         [7, 18, 0, 5],
    #         [23, 24, 2, 15],
    #         [10, 12, 13, 22],
    #         [14, 17, 9, 16],
    #         [3, 26, 15, 23],
    #         [2, 24, 8, 20],
    #         [4, 25, 11, 21],
    #         [6, 17, 0, 4],
    #         [26, 27, 5, 18],
    #         [9, 11, 12, 21],
    #         [13, 16, 8, 15],
    #         [2, 25, 14, 22],
    #         [20, 25, 4, 16],
    #         [3, 24, 10, 20],
    #         [5, 16, 0, 3],
    #         [25, 26, 4, 17],
    #         [8, 10, 11, 20],
    #         [12, 15, 7, 14],
    #         [22, 26, 11, 19],
    #         [22, 27, 6, 18],
    #         [2, 23, 9, 19],
    #         [4, 15, 0, 2],
    #         [24, 25, 3, 16],
    #         [7, 9, 10, 19],
    #         [11, 14, 6, 13],
    #         [23, 27, 12, 20],
    #         [21, 26, 5, 17],
    #         [21, 27, 7, 17],
    #         [3, 14, 0, 1],
    #     ]
    elif number_of_players >= 28:
        player_idxs = await generate_28_plus_schedule(number_of_players)
    rounds = []
    matches = []
    idx = 0
    for match in player_idxs:
        matches.append(
            [
                (players[match[0]], players[match[1]]),
                (players[match[2]], players[match[3]]),
            ]
        )
        idx += 1

        if idx == match_per_round:
            rounds.append(matches)
            matches = []
            idx = 0

    return rounds


async def team_americano(players):
    """
    Create team matches according to the rules of americano matchmaking.
    Args:
        players: List of player ids taken from activity_records["players"].
        This is list of lists that contains two player ids.
    Returns:
        matches: List of matches
    """

    num_players = len(players)
    if num_players % 2 != 0:
        players.append(None)
        num_players += 1
    group_a = players[: num_players // 2]
    group_b = players[num_players // 2 :]
    num_rounds = num_players - 1
    matches = []
    for _ in range(num_rounds):
        round_matches = []
        for i in range(num_players // 2):
            player_a = group_a[i]
            player_b = group_b[i]
            if player_a is not None and player_b is not None:
                round_matches.append([player_a, player_b])
        matches.append(round_matches)
        last_player_a = group_a.pop()
        last_player_b = group_b.pop(0)
        group_a.insert(1, last_player_b)
        group_b.append(last_player_a)
    return matches


async def mexicano(players, team=False, matches=None):
    """
    Create matches according to the rules of mexicano matchmaking.
    Args:
        players: List of player ids taken from activity_records["players"].
        This is list of lists that contains two player ids for team games or just list of player ids for single players.
        team: bool
        matches: always None
    Returns:
        matches: List of matches
    """

    groups = [players[i : i + 4] for i in range(0, len(players), 4)]
    matches = []
    for group in groups:
        if team:
            matches.extend(
                (
                    [group[0][0], group[1][0]],
                    [group[2][0], group[3][0]],
                )
            )
        else:
            matches.append([(group[0][0], group[2][0]), (group[1][0], group[3][0])])
    return matches


async def americano_rounds(matches, court_ids, no_courts):
    """
    Create rounds for americano.
    Args:
        matches: List of matches
        court_ids: List of court ids
        no_courts: Number of available courts
    Returns:
        rounds: List of rounds
    """

    rounds = []
    court_assigned = 0
    # Get court ids

    for item in matches:
        round_match = []
        for match in item:
            round_match.append(
                {
                    "court_info": court_ids[court_assigned],
                    "teams": [
                        {
                            "player_1": match[0][0],
                            "player_2": match[0][1],
                            "team_score": 0,
                        },
                        {
                            "player_1": match[1][0],
                            "player_2": match[1][1],
                            "team_score": 0,
                        },
                    ],
                    "winner": None,
                }
            )
            court_assigned += 1
            if court_assigned == no_courts:
                court_assigned = 0
        rounds.append(round_match)
    return rounds


async def team_americano_rounds(matches, court_ids, no_courts):
    """
    Create rounds for team americano.
    Args:
        matches: List of matches
        court_ids: List of court ids
        no_courts: Number of available courts
    Returns:
        rounds: List of rounds
    """

    rounds = []
    court_assigned = 0
    # Get court ids

    for round_count, item in enumerate(matches, start=2):
        for match in item:
            rounds.append(
                {
                    "court_info": court_ids[court_assigned],
                    "teams": [
                        {
                            "player_1": match[0][0],
                            "player_2": match[0][1],
                            "team_score": 0,
                        },
                        {
                            "player_1": match[1][0],
                            "player_2": match[1][1],
                            "team_score": 0,
                        },
                    ],
                    "winner": None,
                }
            )
            court_assigned += 1
            if court_assigned == no_courts:
                court_assigned = 0
    return rounds


async def mexicano_rounds(matches, court_ids, no_courts, team):
    """
    Create rounds for meaxicano and team mexicano.
    Args:
        matches: List of matches
        court_ids: List of court ids
        no_courts: Number of available courts
        team: bool, True means it's for team mexicano
    Returns:
        rounds: List of rounds
    """

    court_assigned = 0
    # Get court ids
    round_matches = []
    for match in matches:
        round_matches.append(
            {
                "court_info": court_ids[court_assigned],
                "teams": [
                    {"player_1": match[0][0], "player_2": match[0][1], "team_score": 0},
                    {"player_1": match[1][0], "player_2": match[1][1], "team_score": 0},
                ],
                "winner": None,
            }
        )
        court_assigned += 1
        if court_assigned == no_courts:
            court_assigned = 0
    return [round_matches]


async def get_players(activity_record_id: str):
    """
    Get a list of player for the given activity record id.
    Args:
        activity_record_id: str
    Returns:
        List of players/ List of lists of players
    """

    try:
        players_info = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].find_one({"_id": ObjectId(activity_record_id)}, {"players": 1})
        assert players_info is not None, "No player list found."
        return players_info["players"]

    except Exception as e:
        utils.raise_exception(e=e)


async def get_court_ids(activity_record_id: str):
    """
    Get a list of court_ids for the given activity record id.
    Args:
        activity_record_id: str
    Returns:
        List of court_ids
    """

    court_ids_info = mongodb_client[DBInfo.database][
        CollInfo.activity_records
    ].find_one({"_id": ObjectId(activity_record_id)}, {"court_ids": 1})
    assert court_ids_info is not None, "No court id found."
    return court_ids_info["court_ids"]


async def make_rounds(tournament_type, players, court_ids, no_courts):
    """
    Creates rounds according to tournament type.
    Args:
        tournament_type: any from -> ["Americano", "Team Americano", "Mexicano", "Team Mexicano"]
        players: List of players/ List of lists of players
        court_ids: List of court_ids
        no_courts: Number of available courts
    Returns:
        List of rounds
    """
    if tournament_type == "Tournament":
        return []
    if tournament_type == "Americano":
        matches = await americano(players)
        rounds = await americano_rounds(matches, court_ids, no_courts)
    if tournament_type == "Team Americano":
        matches = await team_americano(players)
        rounds = await americano_rounds(matches, court_ids, no_courts)
    if tournament_type == "Mexicano":
        players_score = [[player, 0] for player in players]
        matches = await mexicano(players_score, False)
        rounds = await mexicano_rounds(matches, court_ids, no_courts, False)
    if tournament_type == "Team Mexicano":
        players_score = [[player, 0] for player in players]
        matches = await mexicano(players_score, True)
        rounds = await mexicano_rounds(matches, court_ids, no_courts, True)

    return rounds


async def get_match_per_round(tournament_type, no_participants):
    """
    Depending on the type of tournament returns the number of matches per round.
    Args:
        tournament_type: any from -> ["Americano", "Team Americano", "Mexicano", "Team Mexicano"]
        no_participants: int
    Returns:
        match_per_round
    """

    try:
        return (
            math.floor(no_participants / 2)
            if tournament_type in ["Team Americano", "Team Mexicano"]
            else no_participants / 4
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_no_of_rounds(tournament_type, no_participants):
    """
    Depending on the type of tournament returns the number of rounds.
    Args:
        tournament_type: any from -> ["Americano", "Team Americano", "Mexicano", "Team Mexicano"]
        no_participants: int
    Returns:
        no_of_rounds
    """

    try:
        if tournament_type in ["Team Americano", "Team Mexicano"]:
            return (
                max(0, no_participants - 1)
                if no_participants % 2 == 0
                else max(0, no_participants)
            )
        else:
            return max(0, no_participants - 1)

    except Exception as e:
        utils.raise_exception(e=e)


async def base_activity_history(
    club_id, activity_id, activity_record_id, activity_type, number_of_points
):
    """
    Creates the basic activity history given the information.
    Args:
        club_id: str
        activity_id: str
        activity_record_id: str
        activity_type: str
        number_of_points: int
    Returns:
        schemas.ActivityHistory
    """

    try:
        return {
            "club_id": club_id,
            "activity_id": activity_id,
            "activity_record_id": activity_record_id,
            "activity_type": activity_type,
            "record": {
                "tournament_type": None,
                "max_players": 0,
                "no_participants": 0,
                "no_rounds": 0,
                "match_per_round": 0,
                "court_ids": None,
                "number_of_points": number_of_points,
                "summary": [],
                "rounds": [],
            },
        }

    except Exception as e:
        utils.raise_exception(e=e)


async def create_summary(players, summary=None):
    """
    Creates the basic summary of tournament given the information.
    Args:
        playters: List of players
        summary: Always None
    Returns:
        schemas.TournamentSummary
    """
    try:
        if summary is None:
            summary = []

        if not players:
            return summary

        team = isinstance(players[0], list)

    except Exception as e:
        utils.raise_exception(e=e)

    for player in players:
        if team:
            player_info = [
                await internal.get_player_info(player[0]),
                await internal.get_player_info(player[1]),
            ]
        else:
            player_info = [
                await internal.get_player_info(player),
            ]

        summary.append(
            {
                "player_info": player_info,
                "matches": [],
                "points_won": 0,
                "points_lost": 0,
                "total_points_played": 0,
                "arrived": False,
            }
        )
    return summary


async def max_player_check(activity_id: str, current_max: int):
    """
    Check if the max player count has changed.

    Args:
       activity_id: str
       current_max: int

    Returns:
        bool
    """
    try:
        activity_booking = mongodb_client[DBInfo.database][
            CollInfo.tournaments
        ].find_one({"_id": ObjectId(activity_id)})
        assert (
            activity_booking is not None
        ), f"Could not find the booking for activity id: {activity_id}"
        return activity_booking["no_of_players"] != current_max

    except Exception as e:
        utils.raise_exception(e=e)


async def create_activity_history(activity_record_id: str):
    """
    Creates activity history given activity_record_id.
    Args:
        activity_record_id: str
    Returns:
        schemas.ActivityHistory
    """

    try:
        # Get booking and activity information
        activity_record = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].find_one({"_id": ObjectId(activity_record_id)})

        assert (
            activity_record is not None
        ), f"Could not find the activity record for activity id: {activity_record_id}"

        activity_booking = mongodb_client[DBInfo.database][
            CollInfo.tournaments
        ].find_one({"_id": ObjectId(activity_record["activity_id"])})

        assert (
            activity_booking is not None
        ), f"Could not find the booking for activity id: {activity_record['activity_id']}"

        # Create an activity history
        activity_history = await base_activity_history(
            activity_record["club_id"],
            activity_record["activity_id"],
            activity_record_id,
            activity_record["activity_type"],
            activity_booking["number_of_points"],
        )

        # Set tournament type
        activity_history["record"]["tournament_type"] = activity_booking[
            "tournament_type"
        ]

        # Get max players
        activity_history["record"]["max_players"] = activity_booking["no_of_players"]

    except Exception as e:
        utils.raise_exception(e=e)

    # Get players or teams
    players = await get_players(activity_record_id)
    activity_history["record"]["no_participants"] = len(players)

    # Create summary
    activity_history["record"]["summary"] = await create_summary(players)

    # Court assignment
    no_courts = len(activity_record["court_ids"])  # type: ignore
    activity_history["record"]["court_ids"] = activity_record["court_ids"]  # type: ignore

    # Fix the no of match per round
    activity_history["record"]["match_per_round"] = await get_match_per_round(
        activity_booking["tournament_type"],  # type: ignore
        activity_history["record"]["no_participants"],
    )

    try:
        # Fix no of rounds
        if "number_of_rounds" in activity_booking.keys():  # type: ignore
            activity_history["record"]["no_rounds"] = activity_booking[  # type: ignore
                "number_of_rounds"
            ]
        else:
            activity_history["record"]["no_rounds"] = await get_no_of_rounds(
                activity_booking["tournament_type"],  # type: ignore
                activity_history["record"]["no_participants"],
            )

        # Create rounds
        # Schedule is empty if requirement for total number of players is not met
        if (
            activity_history["record"]["no_participants"] != 0
            and activity_history["record"]["no_participants"] > 1
            and activity_history["record"]["no_participants"]
            == activity_booking["no_of_players"]  # type: ignore
        ):
            if activity_history["record"]["no_participants"] % 4 == 0:

                activity_history["record"]["rounds"] = await make_rounds(
                    activity_booking["tournament_type"],  # type: ignore
                    players,
                    activity_history["record"]["court_ids"],
                    no_courts,
                )

            elif activity_booking["tournament_type"] == "Team Americano":  # type: ignore
                activity_history["record"]["rounds"] = await make_rounds(
                    activity_booking["tournament_type"],  # type: ignore
                    players,
                    activity_history["record"]["court_ids"],
                    no_courts,
                )

        # mongodb_client[DBInfo.database][CollInfo.tournament_matchmakings].insert_one(
        #     activity_history
        # )
        mongodb_client[DBInfo.database][CollInfo.tournament_matchmakings].update_one(
            {"activity_record_id": activity_record_id},
            {"$set": activity_history},
            upsert=True,
        )
        return activity_history

    except Exception as e:
        utils.raise_exception(e=e)


async def delete_activity_history(activity_record_id: str):
    """
    Deletes activity history given activity_record_id.
    Args:
        activity_record_id: str
    """
    try:
        mongodb_client[DBInfo.database][CollInfo.tournament_matchmakings].delete_one(
            {"activity_record_id": activity_record_id}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def replace_court_and_player_id_with_name(activity_history):
    """
    Replace activity history court player id with info

    Args:
        activity_history: schemas.ActivityHistory

    Returns:
        schemas.ActivityHistory
    """
    players = await get_players(activity_history["activity_record_id"])

    if players == []:
        return activity_history

    court_map = await internal.get_court_info_map_list(
        activity_history["record"]["court_ids"]
    )

    try:
        team = isinstance(players[0], list)
        for _round in activity_history["record"]["rounds"]:
            for _match in _round:

                assert (
                    _match["court_info"] in court_map
                ), f"Court information was not found: {_match['court_info']}"

                # Update the court info in the match
                _match["court_info"] = court_map[_match["court_info"]]
                for _team in _match["teams"]:
                    if team:
                        summary_idx = players.index(
                            [_team["player_1"], _team["player_2"]]
                        )
                        _team["player_1"] = activity_history["record"]["summary"][
                            summary_idx
                        ]["player_info"][0]
                        _team["player_2"] = activity_history["record"]["summary"][
                            summary_idx
                        ]["player_info"][1]
                    else:
                        summary_idx_1 = players.index(_team["player_1"])
                        summary_idx_2 = players.index(_team["player_2"])
                        _team["player_1"] = activity_history["record"]["summary"][
                            summary_idx_1
                        ]["player_info"][0]
                        _team["player_2"] = activity_history["record"]["summary"][
                            summary_idx_2
                        ]["player_info"][0]

        return activity_history
    except Exception as e:
        utils.raise_exception(e=e)


async def get_no_of_rounds_from_db(activity_id):
    """
    Check if no_of_rounds has changed.
    Args:
        activity_record_id: str
    Returns:
        int
    """

    activity_booking = mongodb_client[DBInfo.database][CollInfo.tournaments].find_one(
        {"_id": ObjectId(activity_id)}
    )
    assert (
        activity_booking is not None
    ), f"Could not find the booking for activity id: {activity_id}"
    return activity_booking["number_of_rounds"]


async def get_start_datetime(activity_record_id: str):
    """
    Get a list of player for the given activity record id.
    Args:
        activity_record_id: str
    Returns:
        List of players/ List of lists of players
    """

    try:
        start_datetime = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].find_one({"_id": ObjectId(activity_record_id)}, {"start_datetime": 1})
        assert start_datetime is not None, "No activity record found."
        return start_datetime["start_datetime"]

    except Exception as e:
        utils.raise_exception(e=e)


async def tournament_matchmaking_helper(
    activity_record_id: str, create_summary: bool = False, override: bool = False
):
    """
    Creates activity history if there's none, updates it if there's a change in participant
    number or court id, fetches the activity history otherwise

    Args:
        activity_record_id: str
    Returns:
        schemas.ActivityHistory
    """

    try:
        activity_history = mongodb_client[DBInfo.database][
            CollInfo.tournament_matchmakings
        ].find_one({"activity_record_id": activity_record_id})

    except Exception as e:
        utils.raise_exception(e=e)

    # Create new schedule if one does not exist
    if activity_history is None:
        activity_history = await create_activity_history(activity_record_id)
    elif len(
        activity_history["record"].get("rounds", [])
    ) > 0 and await get_start_datetime(activity_record_id) <= round(
        datetime.datetime.utcnow().timestamp() * 1000
    ):
        activity_history = activity_history
    # If participant number, court id, max_round_number or max participant count changes recreate schedule
    elif (
        override
        or activity_history["record"]["no_participants"]
        != len(await get_players(activity_record_id))
        or activity_history["record"]["court_ids"]
        != await get_court_ids(activity_record_id)
        or activity_history["record"]["no_rounds"]
        != await get_no_of_rounds_from_db(activity_history["activity_id"])
        or (
            await max_player_check(
                activity_history["activity_id"],
                activity_history["record"]["max_players"],
            )
        )
    ):
        # await delete_activity_history(activity_record_id)
        activity_history = await create_activity_history(activity_record_id)

    if not create_summary:
        activity_history = await replace_court_and_player_id_with_name(activity_history)
        # Just fetch schedule otherwise
        return schemas.ActivityHistory(**activity_history)


async def update_tournament_summary(
    activity_record_id,
    players,
    tournament_info,
    player_id,
    points_won,
    points_lost,
    points_played,
    edit,
    current_winner_team,
    winner_team,
):
    """
    Update tournament summary.
    Args:
        activity_record_id: str
        players: List
        tournament_info: scemas.TournamentRecord
        player_id: str
        points_won: int
        points_lost: int
        points_played: int
        edit: bool
        current_winner_team: int
        winner_team: int
    Returns:
        tournament_info: scemas.TournamentRecord
    """

    summary_idx = players.index(player_id)
    if edit:
        if current_winner_team == 0:
            tournament_info["summary"][summary_idx]["matches"].remove(0)
        else:
            tournament_info["summary"][summary_idx]["matches"].remove(1)
    if winner_team == 0:
        tournament_info["summary"][summary_idx]["matches"].append(0)
    else:
        tournament_info["summary"][summary_idx]["matches"].append(1)

    tournament_info["summary"][summary_idx]["points_won"] += points_won
    tournament_info["summary"][summary_idx]["points_lost"] += points_lost
    tournament_info["summary"][summary_idx]["total_points_played"] += points_played

    return tournament_info


async def update_flag(edit, tournament_info, round_idx):
    """
    Check if updating score is allowed.
    Args:
        edit: bool
        tournament_info: schemas.TournamentRecord
        round_idx: int
    Returns:
        bool
    """

    return bool(
        (
            edit
            and tournament_info["tournament_type"] in ["Mexicano", "Team Meaxicano"]
            and round_idx < len(tournament_info["rounds"])
        )
    )


async def get_winner(team_1_score: int, team_2_score: int):
    """
    Get the winner given team score.
    Args:
        team_1_score: int
        team_2_score: int
    Returns:
        winner: str -> Team 1, Team 2, Draw
        team_1_winner: int -> 1 if winner is team 1
        team_2_winner: int -> 0 if winner is team 1
    """

    winner = None
    team_1_winner = 0
    team_2_winner = 0
    if team_1_score > team_2_score:
        winner = "Team 1"
        team_1_winner = 1
    elif team_1_score < team_2_score:
        winner = "Team 2"
        team_2_winner = 1
    else:
        winner = "Draw"
    return winner, team_1_winner, team_2_winner


async def get_tournament_info(activity_record_id: str):
    """
    Get tournament record.
    Args:
        activity_record_id: str
    Returns:
        schemas.TournamentRecord
    """

    tournament_info = mongodb_client[DBInfo.database][
        CollInfo.tournament_matchmakings
    ].find_one(
        {"activity_record_id": activity_record_id},
        {"record"},
    )
    assert tournament_info is not None, "No record found for tournament."
    return tournament_info["record"]


async def get_tournament_brackets_db(activity_record_id: str, tournament_summary=None):
    """
    Get tournament bracket from summary
    Args:
        activity_records_id: str
    Returns:
        schemas.TournamentBracket
    """

    # Get record
    try:
        if tournament_summary is None:
            await tournament_matchmaking_helper(activity_record_id, True)

            tournament_summary = mongodb_client[DBInfo.database][
                CollInfo.tournament_matchmakings
            ].find_one(
                {"activity_record_id": activity_record_id},
                {"record.summary"},
            )
            assert tournament_summary is not None, "No summary found for tournament."
            tournament_summary = tournament_summary["record"]

        brackets = [
            {
                "player_info": item["player_info"],
                "total_matches": len(item["matches"]),
                "matches_won": sum(item["matches"]),
                "point_difference": item["points_won"] - item["points_lost"],
                "total_points": item["points_won"],
            }
            for item in tournament_summary["summary"]
        ]

        return sorted(
            brackets,
            key=lambda e: (e["total_points"], e["point_difference"], e["matches_won"]),
            reverse=True,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def create_next_mexicano_round(
    activity_record_id: str, round_idx: int, query: bool = False
):
    """
    Create next round of mexicano if there are rounds left.
    Args:
        activity_record_id: str
        round_idx: int
        query: bool (To add a new round when specifically instructed)
    """

    # Get tournament info
    tournament_info = await get_tournament_info(activity_record_id)
    if tournament_info["no_rounds"] == len(tournament_info["rounds"]):
        return "Maximum number of rounds reached."
    # Create new round for Mexicano and Team Mexicano
    create_round = True
    if tournament_info["tournament_type"] in ["Mexicano", "Team Mexicano"]:
        for match in tournament_info["rounds"][round_idx]:
            if match["winner"] is None or not create_round:
                create_round = False
                break

        if create_round:
            player_info = await get_tournament_brackets_db(
                activity_record_id, tournament_info
            )
            # If team game
            team = tournament_info["tournament_type"] not in ["Mexicano", "Americano"]

            player_score = (
                [
                    [
                        [
                            player["player_info"][0]["player_id"],
                            player["player_info"][1]["player_id"],
                        ],
                        player["total_points"],
                    ]
                    for player in player_info
                ]
                if team
                else [
                    [player["player_info"][0]["player_id"], player["total_points"]]
                    for player in player_info
                ]
            )
            if tournament_info["tournament_type"] == "Mexicano":
                matches = await mexicano(player_score, team=False)
                rounds = await mexicano_rounds(
                    matches,
                    tournament_info["court_ids"],
                    len(tournament_info["court_ids"]),
                    False,
                )
            else:
                matches = await mexicano(player_score, team=True)
                rounds = await mexicano_rounds(
                    matches,
                    tournament_info["court_ids"],
                    len(tournament_info["court_ids"]),
                    True,
                )

            mongodb_client[DBInfo.database][
                CollInfo.tournament_matchmakings
            ].update_one(
                {"activity_record_id": activity_record_id},
                {"$push": {"record.rounds": rounds[0]}},
            )
    return "Created"


async def update_score_db(
    activity_record_id: str,
    round_idx: int,
    match_idx: int,
    team_1_score: int,
    team_2_score: int,
):
    """
    Updates score of a match. Returns string declaring winner or states if the score can't be updated.
    Args:
        activity_record_id: str
        round_idx: int -> from 0 to len(rounds)
        match_idx: int -> from 0 to len(matches)
        team_1_score: int
        team_2_score: int
    Returns:
        string -> [Team 1, Team 2, Draw, "Cannot Update"]
    """
    try:
        winner, team_1_winner, team_2_winner = await get_winner(
            team_1_score, team_2_score
        )

        # Get tournament info
        tournament_info = await get_tournament_info(activity_record_id)

        if (
            round_idx + 1 > tournament_info["no_rounds"]
            or match_idx + 1 > tournament_info["match_per_round"]
        ):
            return "Cannot Update"

        # Edit or update score flag
        current_score_1 = tournament_info["rounds"][round_idx][match_idx]["teams"][0][
            "team_score"
        ]
        current_score_2 = tournament_info["rounds"][round_idx][match_idx]["teams"][1][
            "team_score"
        ]
        edit = True
        if current_score_1 == 0 and current_score_2 == 0:
            edit = False
            curr_1_win = 0
            curr_2_win = 0
        else:
            current_winner, curr_1_win, curr_2_win = await get_winner(
                current_score_1, current_score_2
            )

        # If it is a previous round of mexicano score cannot be updated
        if (
            edit
            and tournament_info["tournament_type"] in ["Mexicano", "Team Mexicano"]
            and round_idx + 1 != len(tournament_info["rounds"])
        ):
            for _match in tournament_info["rounds"][round_idx + 1]:
                if _match["winner"] is not None:
                    return "Cannot Update"

        # Update score
        mongodb_client[DBInfo.database][CollInfo.tournament_matchmakings].update_one(
            {"activity_record_id": activity_record_id},
            {
                "$set": {
                    f"record.rounds.{round_idx}.{match_idx}.winner": winner,
                    f"record.rounds.{round_idx}.{match_idx}.teams.0.team_score": team_1_score,
                    f"record.rounds.{round_idx}.{match_idx}.teams.1.team_score": team_2_score,
                }
            },
        )
        players = await get_players(activity_record_id)

        # Calculate points
        points_won_t1 = (current_score_1 - team_1_score) * -1
        points_lost_t1 = (current_score_2 - team_2_score) * -1
        points_played = (
            (current_score_1 + current_score_2) - (team_1_score + team_2_score)
        ) * -1

        # If it's a team game
        if tournament_info["tournament_type"] in ["Team Americano", "Team Mexicano"]:

            for team in range(2):
                if team == 0:
                    points_won = points_won_t1
                    points_lost = points_lost_t1
                    current_winner_team = curr_1_win
                    winner_team = team_1_winner
                    player_id = [
                        tournament_info["rounds"][round_idx][match_idx]["teams"][0][
                            "player_1"
                        ],
                        tournament_info["rounds"][round_idx][match_idx]["teams"][0][
                            "player_2"
                        ],
                    ]
                else:
                    points_won = points_lost_t1
                    points_lost = points_won_t1
                    current_winner_team = curr_2_win
                    winner_team = team_2_winner
                    player_id = [
                        tournament_info["rounds"][round_idx][match_idx]["teams"][1][
                            "player_1"
                        ],
                        tournament_info["rounds"][round_idx][match_idx]["teams"][1][
                            "player_2"
                        ],
                    ]

                # Updating team 1 score

                tournament_info = await update_tournament_summary(
                    activity_record_id,
                    players,
                    tournament_info,
                    player_id,
                    points_won,
                    points_lost,
                    points_played,
                    edit,
                    current_winner_team,
                    winner_team,
                )

        # If it is not a team game
        else:
            for team in range(2):
                if team == 0:
                    points_won = points_won_t1
                    points_lost = points_lost_t1
                    current_winner_team = curr_1_win
                    winner_team = team_1_winner
                else:
                    points_won = points_lost_t1
                    points_lost = points_won_t1
                    current_winner_team = curr_2_win
                    winner_team = team_2_winner
                for player_idx in ["player_1", "player_2"]:
                    # Updating player 1 of team 1 score
                    player_id = tournament_info["rounds"][round_idx][match_idx][
                        "teams"
                    ][team][player_idx]
                    tournament_info = await update_tournament_summary(
                        activity_record_id,
                        players,
                        tournament_info,
                        player_id,
                        points_won,
                        points_lost,
                        points_played,
                        edit,
                        current_winner_team,
                        winner_team,
                    )

        # Update score
        mongodb_client[DBInfo.database][CollInfo.tournament_matchmakings].update_one(
            {"activity_record_id": activity_record_id},
            {"$set": {"record.summary": tournament_info["summary"]}},
        )
        # await create_next_mexicano_round(activity_record_id, round_idx)
        return winner
    except Exception as e:
        utils.raise_exception(e=e)


async def update_court_db(
    activity_record_id: str, round_idx: int, match_idx: int, court_id: str
):
    """
    Updates the court of a match.
    Args:
        activity_record_id: str
        round_idx: int
        match_idx: int
        court_id: str
    Returns:
        string message
    """

    try:
        # Get record
        tournament_info = mongodb_client[DBInfo.database][
            CollInfo.tournament_matchmakings
        ].find_one(
            {"activity_record_id": activity_record_id},
            {"record.court_ids"},
        )
        assert tournament_info is not None, "No record found for tournament."

        if court_id in tournament_info["record"]["court_ids"]:
            # Update court
            mongodb_client[DBInfo.database][
                CollInfo.tournament_matchmakings
            ].update_one(
                {"activity_record_id": activity_record_id},
                {
                    "$set": {
                        f"record.rounds.{round_idx}.{match_idx}.court_info": court_id
                    }
                },
            )
            return "Court updated."
        else:
            return "Court not selected for tournament."
    except Exception as e:
        utils.raise_exception(e=e)


async def create_new_round_db(activity_record_id: str):
    """
    Create a new round for Mexicano/ Team mexicano

    Args:
        activity_record_id: str
    """
    try:
        # Get record
        tournament_summary = mongodb_client[DBInfo.database][
            CollInfo.tournament_matchmakings
        ].find_one(
            {"activity_record_id": activity_record_id},
            {"record"},
        )
        assert tournament_summary is not None, "No summary found for tournament."

        for match in tournament_summary["record"]["rounds"][-1]:
            if match["winner"] is None:
                return "Current rounds not played."

        if tournament_summary["record"]["tournament_type"] in [
            "Mexicano",
            "Team Mexicano",
        ]:
            return await create_next_mexicano_round(
                activity_record_id,
                len(tournament_summary["record"]["rounds"]) - 1,
                True,
            )

        return "Can only create round for Mexicano and Team Mexicano."
    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_list_tournament_db(activity_record_id: str):
    """Get player id and arrival flag.

    Args:
        activity_record_id: str

    Returns:
        List[schemas.TournamentParticipants]
    """

    await tournament_matchmaking_helper(activity_record_id, True)

    try:
        # Get record
        tournament = mongodb_client[DBInfo.database][
            CollInfo.tournament_matchmakings
        ].find_one(
            {"activity_record_id": activity_record_id},
            {"record.summary"},
        )
        assert tournament is not None, "No summary found for tournament."

        return [
            {
                "player_info": item["player_info"],
                "arrived": item["arrived"],
            }
            for item in tournament["record"]["summary"]
        ]
    except Exception as e:
        utils.raise_exception(e=e)


async def update_participants_flag_db(
    activity_record_id: str, here: bool, player_id: Union[str, List[str]]
):
    """Update arrival flag.

    Args:
        activity_record_id: str
        player_id: Union[str, List[str]]
    """
    try:
        player = player_id[0] if isinstance(player_id, list) else player_id
        # Get record
        mongodb_client[DBInfo.database][CollInfo.tournament_matchmakings].update_one(
            {
                "activity_record_id": activity_record_id,
                "record.summary.player_info.player_id": player,
            },
            {"$set": {"record.summary.$.arrived": here}},
        )
        await tournament_matchmaking_helper(activity_record_id, True)
    except Exception as e:
        utils.raise_exception(e=e)
