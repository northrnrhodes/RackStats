from kivy.event import EventDispatcher
from kivy.properties import StringProperty, NumericProperty, ListProperty
import json
import os
from kivy.app import App
from datetime import datetime





class Player(EventDispatcher):
    name = StringProperty("")
    user_id = StringProperty(None)
    misses = NumericProperty(0)


    #records balls made per rack, length of list is total games played
    balls_made = NumericProperty(0)


    def update_balls_made(self, balls_made):
        if balls_made is not None:
            self.balls_made += balls_made



#temporary data saving logic for local disk

class SaveData():
    @staticmethod
    def get_path(user_data_dir):
        '''retrieves path for match history data inside user_data_dir'''
        #if/elif/else Documents/Library splitting and joined directly to user_data_dir
        return os.path.join(user_data_dir, 'match_history.json')

    @staticmethod
    def get_player_path(user_data_dir):
        '''retrieves path for available users list inside user_data_dir'''
        #if/elif/else Documents/Library splitting and joined directly to user_data_dir
        return os.path.join(user_data_dir, 'player_list.json')

    @classmethod
    def save(cls, data, user_data_dir):
        '''saves match history data to directory'''
        try:
            path = cls.get_path(user_data_dir)
            # ensures the directory returned by get_path(user_data_dir) exists before writing
            os.makedirs(os.path.dirname(path), exist_ok=True)

            with open(path, 'w') as f:
                json.dump(data, f, indent=4)

            print(f"Match data successfully saved to: {path}")

        except Exception as e:
            print(f'Failed to save: {e}')

    @classmethod
    def load(cls, user_data_dir):
        '''loads all game data into memory'''
        #  Loads match_history.json from the new get_path(user_data_dir) path
        path = cls.get_path(user_data_dir)
        if os.path.exists(path):
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                    # Force return empty dict if the file contains something invalid
                    return data if isinstance(data, dict) else {}
            except (json.JSONDecodeError, Exception):
                return {}

        return {}

    @classmethod
    def save_players(cls, players, user_data_dir):
        '''saves player data to directory'''
        try:
            path = cls.get_player_path(user_data_dir)
            # Ensures the directory returned by get_player_path(user_data_dir) exists before writing
            os.makedirs(os.path.dirname(path), exist_ok=True)

            player_data = [
                {'name': p.name, 'user_id': p.user_id}
                for p in players if hasattr(p, 'name')
            ]

            with open(path, 'w') as f:
                json.dump(player_data, f, indent=4)

            print(f"Player data successfully saved to: {path}")
            print("-----------------------------")
            print(json.dumps(player_data, indent=4))
            print("-----------------------------")

        except Exception as e:
            print(f'Failed to save players: {e}')

    @classmethod
    def initialize_new_match(cls, match_id, game_type, user_data_dir):
        history_data = cls.load(user_data_dir)
        today = datetime.now().strftime("%m-%d-%Y")
        app = App.get_running_app()

        if today not in history_data:
            history_data[today] = {}

        #Guard player1/player2 access in case a match starts before a player object is populated
        p1 = getattr(app, "player1", None)
        p2 = getattr(app, "player2", None)


        history_data[today][match_id] = {
            "timestamp": datetime.now().strftime("%I:%M:%S %p"),
            "match_in_progress": True,
            "game_type": game_type,
            "match_seconds": 0,  # <--- Track total match seconds here
            "player1":
                {
                    "name": getattr(p1, "name", "Player 1"),
                    "user_id": getattr(p1, "user_id", None),
                    "wins": 0,
                    "safes": 0,
                    "misses": 0,
                    "fouls": 0,
                    "balls_made": 0,
                },
            "player2":
                {
                    "name": getattr(p2, "name", "Player 2"),
                    "user_id": getattr(p2, "user_id", None),
                    "wins": 0,
                    "safes": 0,
                    "misses": 0,
                    "fouls": 0,
                    "balls_made": 0,
                },
            "games": [],
            "active_rack": {
                "turns": []
            },
        }
        cls.save(history_data, user_data_dir)
        # Keep in-memory app.game_data aligned with disk so get_game_results always sees player1/player2
        if hasattr(app, "game_data") and isinstance(app.game_data, dict):
            app.game_data = history_data

    @classmethod
    def auto_save_match(cls, match_id, current_games_list, user_data_dir, match_in_progress=True, current_turns=None):
        '''Updates active match games list, active rack turns, stats, and match status in real time'''
        app = App.get_running_app()
        history_data = cls.load(user_data_dir)

        current_date = datetime.now().strftime("%m-%d-%Y")
        if current_date not in history_data:
            history_data[current_date] = {}

        #build players payload
        p1 = getattr(app, 'player1', None)
        p2 = getattr(app, 'player2', None)


        if match_id not in history_data[current_date]:
            history_data[current_date][match_id] = {
                "timestamp": datetime.now().strftime("%I:%M:%S %p"),
                "match_in_progress": True,
                "game_type": getattr(app, 'game_type', '8-Ball'),
                "games": [],
                "active_rack": {
                    "turns": []
                },
            }

        match_container = history_data[current_date][match_id]
        # Ensure every game in current_games_list carries match_id, then filter strictly to this match_id
        scoped_games = [dict(g) for g in (current_games_list or []) if isinstance(g, dict)]
        # Update all live metrics directly from app state
        match_container["games"] = scoped_games

        match_container["player1"] = {
            "name": getattr(p1, 'name', 'Player 1'),
            "user_id": getattr(p1, 'user_id', None),
            "wins": getattr(app, 'p1_wins', 0),
            "safes": getattr(app, 'p1_safe', 0),
            "misses": getattr(p1, 'misses', 0),
            "fouls": getattr(app, 'p1_fouls', 0),
            "balls_made": getattr(p1, 'balls_made', 0),
        }

        match_container["player2"] = {
            "name": getattr(p2, 'name', 'Player 2'),
            "user_id": getattr(p2, 'user_id', None),
            "wins": getattr(app, 'p2_wins', 0),
            "safes": getattr(app, 'p2_safe', 0),
            "misses": getattr(p2, 'misses', 0),
            "fouls": getattr(app, 'p2_fouls', 0),
            "balls_made": getattr(p2, 'balls_made', 0),
        }

        match_container["match_in_progress"] = match_in_progress
        if hasattr(app, 'match_seconds'):
            match_container["match_seconds"] = app.match_seconds

        # Purge active_rack when match is no longer in progress; otherwise update turns safely
        if not match_in_progress:
            match_container.pop("active_rack", None)
            saved_turns_count = 0
        else:
            active_rack = match_container.get("active_rack")
            if not isinstance(active_rack, dict):
                active_rack = {}
                match_container["active_rack"] = active_rack

            turns_source = current_turns if current_turns is not None else getattr(app, 'turn_data', [])
            active_rack["turns"] = list(turns_source)
            saved_turns_count = len(active_rack["turns"])

        cls.save(history_data, user_data_dir)
        print(f"Disk sync successful! Saved {saved_turns_count} turns to disk.")

    @classmethod
    def get_unfinished_match(cls, user_data_dir):
        '''
        Scans your permanent match history file (grouped by date -> match_id dict)
        for any match entry where match_ended is False, allowing you to resume an unsubmitted match.
        '''
        history_data = cls.load(user_data_dir)

        # history_data is a dictionary where keys are dates and values are dictionaries of matches
        if isinstance(history_data, dict):
            for date_str, matches_dict in history_data.items():
                if isinstance(matches_dict, dict):
                    for match_id, match in matches_dict.items():
                        if isinstance(match, dict) and match.get("match_in_progress") is True:
                            # Guard active_rack presence and avoid mutating match dict in place
                            if not isinstance(match.get("active_rack"), dict):
                                continue
                            match_copy = dict(match)
                            match_copy["match_id"] = match_id
                            match_copy["match_date"] = date_str
                            return match_copy

        return None

    @classmethod
    def load_players(cls, user_data_dir, player_class):
        # Loads player_list.json from the new get_player_path(user_data_dir) path
        path = cls.get_player_path(user_data_dir)
        if os.path.exists(path):
            try:
                with open(path, 'r') as f:
                    player_data = json.load(f)
                    if isinstance(player_data, list):
                        loaded_players = []
                        for item in player_data:
                            p = player_class(
                                name=item.get("name", ""),
                                user_id=item.get("user_id", "")
                            )
                            loaded_players.append(p)
                        return loaded_players
            except Exception:
                return []

        return []
