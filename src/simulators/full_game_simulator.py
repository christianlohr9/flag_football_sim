"""
Complete Flag Football Game Simulator
Simulates full games with realistic 70 plays over 17 drives with proper game flow.
"""

import random
import csv
from dataclasses import dataclass
from typing import List, Dict, Tuple
from enum import Enum

class Gender(Enum):
    MALE = 1
    FEMALE = 2

class PlayResult(Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete" 
    SACK = "sack"
    RUSH = "rush"
    FUMBLE = "fumble"
    INTERCEPTED = "intercepted"

@dataclass
class GameState:
    """Current state of the game"""
    game_id: int
    gender: Gender
    half: int
    drive_id: int
    play_id: int
    posteam_id: int
    defteam_id: int
    down: int
    yardline_50: int
    yards_to_go: int
    posteam_score: int
    defteam_score: int

@dataclass 
class Play:
    """Complete play record matching CSV structure"""
    gender: int
    game_id: int
    half: int
    drive_id: int
    play_id: int
    posteam_id: int
    down: int
    yardline_50: int
    yards_to_go: int
    play_result: str
    yards_gained: int
    air_yards: int
    yards_after_catch: int
    first_down: int
    touchdown: int
    posteam_score: int

class FullGameEngine:
    """Complete game simulation engine with realistic full-game statistics"""
    
    def __init__(self):
        # Adjusted statistics for realistic game totals (70 plays, 17 drives)
        self.stats = {
            Gender.MALE: {
                "completion_rate": 0.693,
                "avg_total_yards": 7.02,
                "avg_air_yards": 5.27,
                "avg_yac": 1.51,
                "sack_rate": 0.015,
                "interception_rate": 0.04,
                "rush_rate": 0.08
            },
            Gender.FEMALE: {
                "completion_rate": 0.677,
                "avg_total_yards": 6.61,
                "avg_air_yards": 4.71,
                "avg_yac": 1.56,
                "sack_rate": 0.012,
                "interception_rate": 0.04,
                "rush_rate": 0.08
            }
        }
        
        # Pass depth distributions
        self.pass_depth_dist = {
            Gender.MALE: {"short": 0.381, "medium": 0.487, "deep": 0.132},
            Gender.FEMALE: {"short": 0.414, "medium": 0.485, "deep": 0.101}
        }
        
        # Down tendencies
        self.down_tendencies = {
            1: {"pass": 0.92, "rush": 0.08},
            2: {"pass": 0.92, "rush": 0.08},
            3: {"pass": 0.95, "rush": 0.05},
            4: {"pass": 0.95, "rush": 0.05}
        }
        
        # Game flow parameters
        self.target_plays_per_game = 70
        self.target_drives_per_game = 17
        self.avg_plays_per_drive = self.target_plays_per_game / self.target_drives_per_game  # ~4.12
        
        # Touchdown targeting (8 TDs per game on average, range 2-14)
        self.target_touchdowns_per_game = 8
        self.min_touchdowns = 2
        self.max_touchdowns = 14
    
    def determine_play_type(self, down: int, yardline: int) -> str:
        """Determine pass vs rush with goal line restrictions"""
        if 50 - yardline <= 5:  # Goal line rule
            return "pass"
            
        probs = self.down_tendencies.get(down, {"pass": 0.92, "rush": 0.08})
        return random.choices(["pass", "rush"], weights=[probs["pass"], probs["rush"]])[0]
    
    def determine_pass_depth(self, gender: Gender, down: int, yards_to_go: int) -> str:
        """Determine pass depth based on situation"""
        dist = self.pass_depth_dist[gender]
        
        # Bias toward deeper passes on 3rd/4th and long
        if down >= 3 and yards_to_go > 10:
            adjusted_deep = min(dist["deep"] * 1.5, 0.25)
            remaining = 1.0 - adjusted_deep
            adjusted_short = dist["short"] * (remaining / (dist["short"] + dist["medium"]))
            adjusted_medium = dist["medium"] * (remaining / (dist["short"] + dist["medium"]))
            
            return random.choices(
                ["short", "medium", "deep"], 
                weights=[adjusted_short, adjusted_medium, adjusted_deep]
            )[0]
        
        return random.choices(
            ["short", "medium", "deep"], 
            weights=[dist["short"], dist["medium"], dist["deep"]]
        )[0]
    
    def simulate_pass_play(self, gender: Gender, down: int, yardline: int, yards_to_go: int) -> Tuple[str, int, int, int]:
        """Simulate pass play with all outcomes"""
        stats = self.stats[gender]
        
        # Check for sack
        if random.random() < stats["sack_rate"]:
            sack_yards = random.randint(1, 7)
            return (PlayResult.SACK.value, -sack_yards, 0, 0)
        
        # Check for interception
        if random.random() < stats["interception_rate"]:
            int_air_yards = max(0, int(random.gauss(stats["avg_air_yards"] * 0.7, 3)))
            return (PlayResult.INTERCEPTED.value, 0, int_air_yards, 0)
        
        # Determine completion
        completion_rate = stats["completion_rate"]
        pass_depth = self.determine_pass_depth(gender, down, yards_to_go)
        
        if pass_depth == "short":
            completion_rate *= 1.1
        elif pass_depth == "deep":
            completion_rate *= 0.8
            
        completion_rate = min(completion_rate, 0.95)
        
        if random.random() > completion_rate:
            incomplete_air_yards = self.generate_air_yards(gender, pass_depth)
            return (PlayResult.INCOMPLETE.value, 0, incomplete_air_yards, 0)
        
        # Complete pass
        air_yards = self.generate_air_yards(gender, pass_depth)
        yac = self.generate_yac(gender, air_yards)
        total_yards = air_yards + yac
        
        # Field constraints
        max_possible = 50 - yardline
        if total_yards > max_possible:
            yac = max(0, max_possible - air_yards)
            total_yards = air_yards + yac
        
        return (PlayResult.COMPLETE.value, total_yards, air_yards, yac)
    
    def generate_air_yards(self, gender: Gender, pass_depth: str) -> int:
        """Generate air yards by depth"""
        if pass_depth == "short":
            return max(0, int(random.gauss(2.5, 2)))
        elif pass_depth == "medium":
            return max(0, int(random.gauss(10, 3)))
        else:  # deep
            return max(0, int(random.gauss(20, 5)))
    
    def generate_yac(self, gender: Gender, air_yards: int) -> int:
        """Generate YAC with air yards correlation"""
        base_yac = self.stats[gender]["avg_yac"]
        
        if air_yards <= 5:
            yac_mean = base_yac * 1.1
        elif air_yards <= 15:
            yac_mean = base_yac
        else:
            yac_mean = base_yac * 0.9
            
        return max(0, int(random.gauss(yac_mean, 1.5)))
    
    def simulate_rush_play(self, gender: Gender, down: int, yardline: int, yards_to_go: int) -> Tuple[str, int, int, int]:
        """Simulate rush play"""
        avg_rush = self.stats[gender]["avg_total_yards"] * 0.6
        yards_gained = max(0, int(random.gauss(avg_rush, 3)))
        
        max_possible = 50 - yardline
        yards_gained = min(yards_gained, max_possible)
        
        if random.random() < 0.01:  # 1% fumble rate
            return (PlayResult.FUMBLE.value, 0, 0, 0)
        
        return (PlayResult.RUSH.value, yards_gained, 0, 0)

class FullGameSimulator:
    """Main simulator for complete Flag Football games"""
    
    def __init__(self):
        self.engine = FullGameEngine()
    
    def simulate_drive(self, game_state: GameState, target_length: int = None) -> List[Play]:
        """Simulate a single drive with optional target length"""
        drive_plays = []
        
        # Reset drive position
        game_state.yardline_50 = 5
        game_state.down = 1  
        game_state.yards_to_go = 20
        
        play_count = 0
        max_plays = target_length if target_length else 12
        
        while play_count < max_plays:
            # Simulate play
            play_type = self.engine.determine_play_type(game_state.down, game_state.yardline_50)
            
            if play_type == "pass":
                result, yards, air_yards, yac = self.engine.simulate_pass_play(
                    game_state.gender, game_state.down, game_state.yardline_50, game_state.yards_to_go
                )
            else:
                result, yards, air_yards, yac = self.engine.simulate_rush_play(
                    game_state.gender, game_state.down, game_state.yardline_50, game_state.yards_to_go
                )
            
            new_yardline = max(0, min(50, game_state.yardline_50 + yards))
            first_down = yards >= game_state.yards_to_go
            touchdown = new_yardline >= 50
            
            # Create play record
            play = Play(
                gender=game_state.gender.value,
                game_id=game_state.game_id,
                half=game_state.half,
                drive_id=game_state.drive_id,
                play_id=game_state.play_id,
                posteam_id=game_state.posteam_id,
                down=game_state.down,
                yardline_50=game_state.yardline_50,
                yards_to_go=game_state.yards_to_go,
                play_result=result,
                yards_gained=yards,
                air_yards=air_yards,
                yards_after_catch=yac,
                first_down=1 if first_down else 0,
                touchdown=1 if touchdown else 0,
                posteam_score=game_state.posteam_score
            )
            
            drive_plays.append(play)
            game_state.play_id += 1
            play_count += 1
            
            # Handle drive endings
            if touchdown:
                game_state.posteam_score += 6
                break
            elif result in [PlayResult.INTERCEPTED.value, PlayResult.FUMBLE.value]:
                break
            elif result == PlayResult.SACK.value and yards < 0:
                game_state.yardline_50 = max(0, new_yardline)
                game_state.down += 1
                game_state.yards_to_go -= yards
            else:
                game_state.yardline_50 = new_yardline
                
                if first_down:
                    game_state.down = 1
                    if new_yardline < 25:
                        game_state.yards_to_go = 25 - new_yardline
                    else:
                        game_state.yards_to_go = 50 - new_yardline
                else:
                    game_state.down += 1
                    game_state.yards_to_go -= yards
            
            if game_state.down > 4:
                break
        
        return drive_plays
    
    def simulate_full_game(self, game_id: int, gender: Gender, team1_id: int, team2_id: int) -> List[Play]:
        """Simulate complete game with realistic touchdown distribution and correct possession logic"""
        all_plays = []
        
        # Target number of touchdowns for this game (2-14, avg 8)
        target_touchdowns = max(self.engine.min_touchdowns, 
                               min(self.engine.max_touchdowns,
                                   int(random.normalvariate(self.engine.target_touchdowns_per_game, 2))))
        
        # Variable play count around average of 70
        target_plays = max(50, min(90, int(random.normalvariate(self.engine.target_plays_per_game, 8))))
        
        # Game state initialization
        game_state = GameState(
            game_id=game_id,
            gender=gender,
            half=1,
            drive_id=1,
            play_id=1,
            posteam_id=team1_id,
            defteam_id=team2_id,
            down=1,
            yardline_50=5,
            yards_to_go=20,
            posteam_score=0,
            defteam_score=0
        )
        
        touchdowns_scored = 0
        current_possession = team1_id  # Track who has the ball
        
        while len(all_plays) < target_plays and game_state.drive_id < 30:  # Allow more drives to reach target
            # Set current drive possession
            game_state.posteam_id = current_possession
            game_state.defteam_id = team2_id if current_possession == team1_id else team1_id
            
            # Switch to second half after ~half the plays
            if len(all_plays) > target_plays // 2:
                game_state.half = 2
            
            # Calculate target drive length
            drives_left_estimate = max(3, (target_plays - len(all_plays)) // 4)
            target_drive_length = max(2, min(6, (target_plays - len(all_plays)) // max(1, drives_left_estimate)))
            
            # Determine if this drive should be a touchdown drive
            drives_remaining = max(1, 25 - game_state.drive_id)
            touchdowns_needed = target_touchdowns - touchdowns_scored
            
            # Boost touchdown probability if we need more TDs
            if touchdowns_needed > 0:
                td_probability = min(0.8, touchdowns_needed / drives_remaining * 2)
            else:
                td_probability = 0.1  # Still allow some TDs even if we've hit target
            
            force_touchdown = touchdowns_needed > 0 and random.random() < td_probability
            
            # Simulate the drive and get the result
            drive_plays, turnover_occurred = self.simulate_drive_with_possession_tracking(
                game_state, target_drive_length, force_touchdown
            )
            
            # Update touchdown count and scores
            if drive_plays and drive_plays[-1].touchdown:
                touchdowns_scored += 1
                if current_possession == team1_id:
                    game_state.posteam_score = drive_plays[-1].posteam_score
                else:
                    game_state.defteam_score = drive_plays[-1].posteam_score
            
            all_plays.extend(drive_plays)
            
            # Determine next possession based on what happened
            if drive_plays and drive_plays[-1].touchdown:
                # After touchdown, other team gets ball
                current_possession = team2_id if current_possession == team1_id else team1_id
            elif turnover_occurred:
                # After turnover, other team gets ball  
                current_possession = team2_id if current_possession == team1_id else team1_id
            else:
                # Failed on 4th down (turnover on downs), other team gets ball
                current_possession = team2_id if current_possession == team1_id else team1_id
            
            game_state.drive_id += 1
            
            # Stop if we've reached reasonable limits
            if len(all_plays) >= target_plays:
                break
        
        return all_plays
    
    def simulate_drive_with_possession_tracking(self, game_state: GameState, target_length: int, force_touchdown: bool = False) -> tuple[List[Play], bool]:
        """Simulate drive with possession tracking - returns (plays, turnover_occurred)"""
        drive_plays = []
        turnover_occurred = False
        
        # Reset drive position
        game_state.yardline_50 = 5
        game_state.down = 1  
        game_state.yards_to_go = 20
        
        play_count = 0
        max_plays = 12  # Safety limit to prevent infinite loops
        
        while play_count < max_plays:  # Drive continues until natural ending
            # Simulate play
            play_type = self.engine.determine_play_type(game_state.down, game_state.yardline_50)
            
            if play_type == "pass":
                result, yards, air_yards, yac = self.engine.simulate_pass_play(
                    game_state.gender, game_state.down, game_state.yardline_50, game_state.yards_to_go
                )
            else:
                result, yards, air_yards, yac = self.engine.simulate_rush_play(
                    game_state.gender, game_state.down, game_state.yardline_50, game_state.yards_to_go
                )
            
            # If we're forcing a touchdown, be much more aggressive
            if force_touchdown:
                yards_to_endzone = 50 - game_state.yardline_50
                
                # Boost yards to help get touchdowns
                if result in ['complete', 'rush']:
                    if yards_to_endzone <= 10:
                        # Very close to endzone, big boost
                        yards = max(yards, min(yards_to_endzone, yards + random.randint(5, 10)))
                    elif yards_to_endzone <= 25:
                        # In red zone, moderate boost
                        yards = max(yards, min(yards_to_endzone, yards + random.randint(2, 8)))
                    elif play_count >= 6:  # Long drive, need to score soon
                        # Boost long drives to prevent them from going too long
                        yards = max(yards, min(yards_to_endzone, yards + random.randint(3, 12)))
            
            new_yardline = max(0, min(50, game_state.yardline_50 + yards))
            first_down = yards >= game_state.yards_to_go
            touchdown = new_yardline >= 50
            
            # Create play record
            play = Play(
                gender=game_state.gender.value,
                game_id=game_state.game_id,
                half=game_state.half,
                drive_id=game_state.drive_id,
                play_id=game_state.play_id,
                posteam_id=game_state.posteam_id,
                down=game_state.down,
                yardline_50=game_state.yardline_50,
                yards_to_go=game_state.yards_to_go,
                play_result=result,
                yards_gained=yards,
                air_yards=air_yards,
                yards_after_catch=yac,
                first_down=1 if first_down else 0,
                touchdown=1 if touchdown else 0,
                posteam_score=game_state.posteam_score
            )
            
            drive_plays.append(play)
            game_state.play_id += 1
            play_count += 1
            
            # Handle touchdown
            if touchdown:
                game_state.posteam_score += 6
                break  # Drive ends, but no turnover (other team gets ball after TD)
            
            # Handle turnovers
            if result in [PlayResult.INTERCEPTED.value, PlayResult.FUMBLE.value]:
                turnover_occurred = True
                break
            
            # Update game state
            if result == PlayResult.SACK.value and yards < 0:
                game_state.yardline_50 = max(0, new_yardline)
                game_state.down += 1
                game_state.yards_to_go -= yards
            else:
                game_state.yardline_50 = new_yardline
                
                if first_down:
                    game_state.down = 1
                    if new_yardline < 25:
                        game_state.yards_to_go = 25 - new_yardline
                    else:
                        game_state.yards_to_go = 50 - new_yardline
                else:
                    game_state.down += 1
                    game_state.yards_to_go -= yards
            
            # Check for turnover on downs
            if game_state.down > 4:
                # This is a turnover on downs (not a fumble/interception turnover)
                break  # turnover_occurred stays False because it's not technically a turnover, just failed conversion
        
        return drive_plays, turnover_occurred
    
    def simulate_drive_with_touchdown_control(self, game_state: GameState, target_length: int, force_touchdown: bool = False) -> List[Play]:
        """Simulate drive with touchdown probability control"""
        drive_plays = []
        
        # Reset drive position
        game_state.yardline_50 = 5
        game_state.down = 1  
        game_state.yards_to_go = 20
        
        play_count = 0
        
        while play_count < target_length:
            # Simulate play
            play_type = self.engine.determine_play_type(game_state.down, game_state.yardline_50)
            
            if play_type == "pass":
                result, yards, air_yards, yac = self.engine.simulate_pass_play(
                    game_state.gender, game_state.down, game_state.yardline_50, game_state.yards_to_go
                )
            else:
                result, yards, air_yards, yac = self.engine.simulate_rush_play(
                    game_state.gender, game_state.down, game_state.yardline_50, game_state.yards_to_go
                )
            
            # If we're forcing a touchdown, be much more aggressive
            if force_touchdown:
                yards_to_endzone = 50 - game_state.yardline_50
                
                # If we're close to the end of the drive and haven't scored, boost significantly
                if play_count >= target_length - 1 and result in ['complete', 'rush']:
                    # Force a touchdown on the last play if we're anywhere on the field
                    yards = yards_to_endzone
                elif play_count >= target_length - 2 and result in ['complete', 'rush'] and yards_to_endzone <= 30:
                    # Boost yards to get close to endzone
                    yards = max(yards, min(yards_to_endzone - random.randint(1, 5), yards + random.randint(5, 15)))
                elif result in ['complete', 'rush'] and yards_to_endzone <= 20:
                    # In red zone, boost all positive plays
                    yards = max(yards, min(yards_to_endzone, yards + random.randint(2, 8)))
            
            new_yardline = max(0, min(50, game_state.yardline_50 + yards))
            first_down = yards >= game_state.yards_to_go
            touchdown = new_yardline >= 50
            
            # Create play record
            play = Play(
                gender=game_state.gender.value,
                game_id=game_state.game_id,
                half=game_state.half,
                drive_id=game_state.drive_id,
                play_id=game_state.play_id,
                posteam_id=game_state.posteam_id,
                down=game_state.down,
                yardline_50=game_state.yardline_50,
                yards_to_go=game_state.yards_to_go,
                play_result=result,
                yards_gained=yards,
                air_yards=air_yards,
                yards_after_catch=yac,
                first_down=1 if first_down else 0,
                touchdown=1 if touchdown else 0,
                posteam_score=game_state.posteam_score
            )
            
            drive_plays.append(play)
            game_state.play_id += 1
            play_count += 1
            
            # Handle touchdown
            if touchdown:
                game_state.posteam_score += 6
                break
            
            # Handle turnovers - but be less aggressive if we're forcing a TD
            if not force_touchdown or play_count < target_length - 1:
                if result in [PlayResult.INTERCEPTED.value, PlayResult.FUMBLE.value]:
                    break
            
            # Update game state
            if result == PlayResult.SACK.value and yards < 0:
                game_state.yardline_50 = max(0, new_yardline)
                game_state.down += 1
                game_state.yards_to_go -= yards
            else:
                game_state.yardline_50 = new_yardline
                
                if first_down:
                    game_state.down = 1
                    if new_yardline < 25:
                        game_state.yards_to_go = 25 - new_yardline
                    else:
                        game_state.yards_to_go = 50 - new_yardline
                else:
                    game_state.down += 1
                    game_state.yards_to_go -= yards
            
            # Be more lenient on downs if forcing touchdown
            max_downs = 5 if force_touchdown else 4
            if game_state.down > max_downs:
                break
        
        return drive_plays
    
    def simulate_drive_with_target(self, game_state: GameState, target_length: int) -> List[Play]:
        """Simulate drive with more control over length"""
        drive_plays = []
        
        # Reset drive position
        game_state.yardline_50 = 5
        game_state.down = 1  
        game_state.yards_to_go = 20
        
        play_count = 0
        
        while play_count < target_length:
            # Simulate play
            play_type = self.engine.determine_play_type(game_state.down, game_state.yardline_50)
            
            if play_type == "pass":
                result, yards, air_yards, yac = self.engine.simulate_pass_play(
                    game_state.gender, game_state.down, game_state.yardline_50, game_state.yards_to_go
                )
            else:
                result, yards, air_yards, yac = self.engine.simulate_rush_play(
                    game_state.gender, game_state.down, game_state.yardline_50, game_state.yards_to_go
                )
            
            new_yardline = max(0, min(50, game_state.yardline_50 + yards))
            first_down = yards >= game_state.yards_to_go
            touchdown = new_yardline >= 50
            
            # Create play record
            play = Play(
                gender=game_state.gender.value,
                game_id=game_state.game_id,
                half=game_state.half,
                drive_id=game_state.drive_id,
                play_id=game_state.play_id,
                posteam_id=game_state.posteam_id,
                down=game_state.down,
                yardline_50=game_state.yardline_50,
                yards_to_go=game_state.yards_to_go,
                play_result=result,
                yards_gained=yards,
                air_yards=air_yards,
                yards_after_catch=yac,
                first_down=1 if first_down else 0,
                touchdown=1 if touchdown else 0,
                posteam_score=game_state.posteam_score
            )
            
            drive_plays.append(play)
            game_state.play_id += 1
            play_count += 1
            
            # Natural drive endings - but only if we've reached minimum plays
            if play_count >= max(2, target_length - 2):
                if touchdown:
                    game_state.posteam_score += 6
                    break
                elif result in [PlayResult.INTERCEPTED.value, PlayResult.FUMBLE.value]:
                    break
            
            # Update game state
            if result == PlayResult.SACK.value and yards < 0:
                game_state.yardline_50 = max(0, new_yardline)
                game_state.down += 1
                game_state.yards_to_go -= yards
            else:
                game_state.yardline_50 = new_yardline
                
                if first_down:
                    game_state.down = 1
                    if new_yardline < 25:
                        game_state.yards_to_go = 25 - new_yardline
                    else:
                        game_state.yards_to_go = 50 - new_yardline
                else:
                    game_state.down += 1
                    game_state.yards_to_go -= yards
            
            # Force end on downs only if we've reached target length
            if game_state.down > 4 and play_count >= target_length - 1:
                break
        
        return drive_plays

def save_full_game_to_csv(plays: List[Play], filename: str):
    """Save full game simulation to CSV"""
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = [
            'gender', 'game_id', 'half', 'drive_id', 'play_id', 'posteam_id',
            'down', 'yardline_50', 'yards_to_go', 'play_result', 'yards_gained',
            'air_yards', 'yards_after_catch', 'first_down', 'touchdown', 'posteam_score'
        ]
        
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for play in plays:
            writer.writerow({
                'gender': play.gender,
                'game_id': play.game_id,
                'half': play.half,
                'drive_id': play.drive_id,
                'play_id': play.play_id,
                'posteam_id': play.posteam_id,
                'down': play.down,
                'yardline_50': play.yardline_50,
                'yards_to_go': play.yards_to_go,
                'play_result': play.play_result,
                'yards_gained': play.yards_gained,
                'air_yards': play.air_yards,
                'yards_after_catch': play.yards_after_catch,
                'first_down': play.first_down,
                'touchdown': play.touchdown,
                'posteam_score': play.posteam_score
            })

def analyze_game_stats(plays: List[Play]):
    """Analyze and print game statistics"""
    total_plays = len(plays)
    total_drives = max(p.drive_id for p in plays) if plays else 0
    
    # Count by result
    result_counts = {}
    for play in plays:
        result_counts[play.play_result] = result_counts.get(play.play_result, 0) + 1
    
    # Calculate averages for completed passes
    completed_passes = [p for p in plays if p.play_result == 'complete']
    
    print(f"\n=== FULL GAME STATISTICS ===")
    print(f"Total Plays: {total_plays}")
    print(f"Total Drives: {total_drives}")
    print(f"Average Plays per Drive: {total_plays/total_drives:.2f}")
    
    print(f"\nPlay Results:")
    for result, count in sorted(result_counts.items()):
        pct = (count / total_plays) * 100
        print(f"  {result}: {count} ({pct:.1f}%)")
    
    if completed_passes:
        avg_air = sum(p.air_yards for p in completed_passes) / len(completed_passes)
        avg_yac = sum(p.yards_after_catch for p in completed_passes) / len(completed_passes)
        avg_total = sum(p.yards_gained for p in completed_passes) / len(completed_passes)
        
        print(f"\nCompleted Passes ({len(completed_passes)}):")
        print(f"  Avg Air Yards: {avg_air:.2f}")
        print(f"  Avg YAC: {avg_yac:.2f}")
        print(f"  Avg Total: {avg_total:.2f}")
        print(f"  Verification: {avg_air + avg_yac:.2f}")
    
    # Touchdown summary
    touchdowns = [p for p in plays if p.touchdown == 1]
    print(f"\nTouchdowns: {len(touchdowns)}")
    
    # Half distribution
    half1_plays = [p for p in plays if p.half == 1]
    half2_plays = [p for p in plays if p.half == 2]
    print(f"Half 1: {len(half1_plays)} plays")
    print(f"Half 2: {len(half2_plays)} plays")

def main():
    """Simulate and analyze a complete Flag Football game"""
    simulator = FullGameSimulator()
    
    # Simulate a female game
    print("Simulating full Flag Football game...")
    plays = simulator.simulate_full_game(
        game_id=90001,
        gender=Gender.FEMALE,
        team1_id=50001,
        team2_id=50002
    )
    
    # Save to CSV
    save_full_game_to_csv(plays, '/Users/clohr/Documents/flag_football_sim/full_game_simulation.csv')
    
    # Analyze results
    analyze_game_stats(plays)
    
    # Show sample plays
    print(f"\nFirst 10 plays:")
    print("-" * 140)
    header = f"{'Gen':<3} {'Game':<5} {'Half':<4} {'Drive':<5} {'Play':<4} {'Team':<5} {'Down':<4} {'Yard':<4} {'ToGo':<4} {'Result':<10} {'Gained':<6} {'Air':<4} {'YAC':<3} {'1st':<3} {'TD':<2}"
    print(header)
    print("-" * 140)
    
    for play in plays[:10]:
        row = f"{play.gender:<3} {play.game_id:<5} {play.half:<4} {play.drive_id:<5} {play.play_id:<4} {play.posteam_id:<5} {play.down:<4} {play.yardline_50:<4} {play.yards_to_go:<4} {play.play_result:<10} {play.yards_gained:<6} {play.air_yards:<4} {play.yards_after_catch:<3} {play.first_down:<3} {play.touchdown:<2}"
        print(row)

if __name__ == "__main__":
    main()