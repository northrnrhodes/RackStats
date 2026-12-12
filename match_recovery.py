from kivy.app import App
from datetime import datetime
from kivy.uix.popup import Popup
from kivy.properties import DictProperty, ObjectProperty, NumericProperty, BooleanProperty, ListProperty, StringProperty

from data import SaveData, Player


#popup logic for resume match modal
class ResumeMatch(Popup):
    unfinished_match = DictProperty({})

    def __init__(self, unfinished_match, **kwargs):
        super().__init__(**kwargs)
        self.unfinished_match = unfinished_match

    def resume_match(self):
        '''Unpacks all app variables, restores state, and navigates to the match screen'''
        app = App.get_running_app()
        match_data = self.unfinished_match or {}

        # 1. Unpack basic match metadata
        app.match_id = match_data.get("match_id", "")
        app.game_type = match_data.get("game_type", "")
        app.match_in_progress = True
        app.game_active = True  # Rack was active when interrupted

        # Restore the latest active rack & turns
        games_list = match_data.get("games", [])
        active_rack = match_data.get("active_rack") or {}
        app.turn_data = list(active_rack.get("turns") or [])

        # Read the new top-level 'players' list first, with fallbacks for older saves
        players_list = match_data.get("players") or []
        p1_entry = players_list[0] if len(players_list) >= 1 and isinstance(players_list[0], dict) else {}
        p2_entry = players_list[1] if len(players_list) >= 2 and isinstance(players_list[1], dict) else {}

        # Keep game/top-level dict fallbacks in case 'players' is absent in older match records
        latest_game = games_list[-1] if games_list else {}
        p1_game = latest_game.get("player1") or match_data.get("player1") or {}
        p2_game = latest_game.get("player2") or match_data.get("player2") or {}

        # Fallback using unique player names from turns when no saved player metadata exists
        seen_players = []
        for t in app.turn_data:
            p_name = t.get("player")
            if p_name and p_name not in seen_players:
                seen_players.append(p_name)

        p1_fallback_name = seen_players[0] if len(seen_players) >= 1 else "Player 1"
        p2_fallback_name = seen_players[1] if len(seen_players) >= 2 else "Player 2"

        # Ensure Player instances exist if app.player1 / app.player2 are None
        if getattr(app, "player1", None) is None:
            app.player1 = Player()
        if getattr(app, "player2", None) is None:
            app.player2 = Player()

        # Pull player1 name and user_id from 'players' entry first, then fallbacks
        app.player1.name = (
                p1_entry.get("player1")
                or p1_entry.get("name")
                or p1_game.get("name")
                or p1_fallback_name
        )
        app.player1.user_id = (
            p1_entry.get("user_id")
            if "user_id" in p1_entry
            else p1_game.get("user_id", getattr(app.player1, "user_id", ""))
        )
        if hasattr(app.player1, "balls_made"):
            app.player1.balls_made = p1_game.get("balls_made", 0)

        # Pull player2 name and user_id from 'players' entry first, then fallbacks
        app.player2.name = (
                p2_entry.get("player2")
                or p2_entry.get("name")
                or p2_game.get("name")
                or p2_fallback_name
        )
        app.player2.user_id = (
            p2_entry.get("user_id")
            if "user_id" in p2_entry
            else p2_game.get("user_id", getattr(app.player2, "user_id", ""))
        )
        if hasattr(app.player2, "balls_made"):
            app.player2.balls_made = p2_game.get("balls_made", 0)

        # Restore match/rack counters and wins/safeties
        app.match_count = len(games_list) + 1
        app.p1_wins = match_data.get("player1_wins", 0)
        app.p2_wins = match_data.get("player2_wins", 0)
        app.p1_safe = match_data.get("player1_safes", 0)
        app.p2_safe = match_data.get("player2_safes", 0)
        app.p1_fouls = match_data.get("player1_fouls", 0)
        app.p2_fouls = match_data.get("player2_fouls", 0)

        completed_turns = sum(
            game.get("total_turns", game.get("total_innings", 0) * 2)
            for game in games_list
        )
        active_rack_turns = len(app.turn_data)
        saved_total_turns = match_data.get("total_turns", 0)

        app.turns = max(saved_total_turns, completed_turns + active_rack_turns)
        app.innings = app.turns // 2
        app.rack_turn_count = active_rack_turns


        print("DEBUG p1/p2:", app.player1.name, app.player2.name)
        print("DEBUG match keys:", list(match_data.keys()), "active_rack keys:", list(active_rack.keys()))
        print("DEBUG last turn:", app.turn_data[-1] if app.turn_data else None)


        # Determine who shoots next based on latest turn or previous rack winner
        # Consolidated duplicate current_player blocks into a single resolution path
        if app.turn_data:
            last_turn_player_name = app.turn_data[-1].get("player", "")
            if last_turn_player_name == app.player1.name:
                app.current_player = app.player2
            elif last_turn_player_name == app.player2.name:
                app.current_player = app.player1
            else:
                app.current_player = app.player1
        elif games_list:
            winner_name = latest_game.get("match_winner", "")
            app.current_player = app.player2 if winner_name == app.player1.name else app.player1
        else:
            app.current_player = app.player1

        # Restore current turn timer
        if app.turn_data:
            app.seconds_passed = app.turn_data[-1].get("turn_time", 0)
        else:
            app.seconds_passed = 0
        t_mm, t_ss = divmod(app.seconds_passed, 60)
        app.timer_text = f"{t_mm:02}:{t_ss:02}"

        # Calculate total match time once without double-overwriting
        # Removed early duplicate match_seconds assignment and computed total match time once
        active_rack_seconds = sum(turn.get("turn_time", 0) for turn in app.turn_data)
        completed_racks_seconds = 0
        for game in games_list:
            rack_time_str = game.get("rack_time", "00:00")
            parts = str(rack_time_str).split(":")
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                completed_racks_seconds += int(parts[0]) * 60 + int(parts[1])

        saved_match_seconds = match_data.get("match_seconds", 0)
        app.match_seconds = max(saved_match_seconds, completed_racks_seconds + active_rack_seconds)
        m_mm, m_ss = divmod(app.match_seconds, 60)
        app.match_time = f"{m_mm:02}:{m_ss:02}"

        print(f"Resumed match {app.match_id} | Current Shooter: {app.current_player.name} | Time: {app.match_time}")

        # 8. Navigate to match screen, start clock, and close popup
        app.change_screen('match_screen8')
        app.start_timer()
        self.dismiss()




    def discard_match(self):
        '''Deletes/discards partial match data and goes to a fresh setup screen'''
        app = App.get_running_app()

        # ---Grab match_id directly from self.unfinished_match instead of app.match_id ---
        target_match_id = self.unfinished_match.get("match_id", "")
        # grab date of match_id found in unfinished match
        target_date = self.unfinished_match.get("match_date") or datetime.now().strftime("%m-%d-%Y")
        print(f"Attempting to discard match ID: {target_match_id} for date: {target_date}")

        # CHANGED: Load directly from disk via SaveData.load() instead of relying on potentially stale app.game_data
        history_data = SaveData.load(app.user_data_dir)
        deleted = False

        if isinstance(history_data, dict):
            # CHANGED: Check target_date first using the loaded history_data dictionary
            if target_date in history_data and isinstance(history_data[target_date], dict):
                if target_match_id in history_data[target_date]:
                    del history_data[target_date][target_match_id]
                    if not history_data[target_date]:
                        del history_data[target_date]
                    deleted = True

            # CHANGED: Added fallback scan across all date keys in case match_date is missing or differs
            if not deleted:
                for date_str, matches_dict in list(history_data.items()):
                    if isinstance(matches_dict, dict) and target_match_id in matches_dict:
                        del matches_dict[target_match_id]
                        if not matches_dict:
                            del history_data[date_str]
                        deleted = True
                        break

        if deleted:
            # CHANGED: Call SaveData.save() directly and sync the updated dictionary back to app.game_data
            SaveData.save(history_data, app.user_data_dir)
            app.game_data = history_data
            print(f"Match {target_match_id} completely deleted from match history.")
        else:
            print(f"Warning: Match {target_match_id} was not found in match history.")

        self.dismiss()

        # Reset app state flags and return to setup screen
        app.match_in_progress = False
        # CHANGED: Removed redundant app.match_started = False flag
        app.game_active = False
        app.change_screen('setup_screen')
