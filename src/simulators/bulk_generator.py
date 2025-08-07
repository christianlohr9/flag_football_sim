"""
Bulk Flag Football Game Generator
Generates multiple complete games for training data.
"""

import csv
import os
import sys
from datetime import datetime
from typing import List, Dict
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
import logging

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from .full_game_simulator import FullGameSimulator, Gender, Play

class BulkGameGenerator:
    """Generate multiple Flag Football games in bulk"""
    
    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        self.simulator = FullGameSimulator()
        
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(os.path.join(output_dir, 'generation.log')),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def generate_single_game(self, game_config: Dict) -> List[Play]:
        """Generate a single game with given configuration"""
        try:
            plays = self.simulator.simulate_full_game(
                game_id=game_config['game_id'],
                gender=game_config['gender'],
                team1_id=game_config['team1_id'],
                team2_id=game_config['team2_id']
            )
            return plays
        except Exception as e:
            self.logger.error(f"Error generating game {game_config['game_id']}: {str(e)}")
            return []
    
    def generate_games_batch(self, num_games: int, start_game_id: int = 90000) -> List[List[Play]]:
        """Generate a batch of games sequentially"""
        all_games = []
        
        for i in range(num_games):
            game_id = start_game_id + i
            
            # Randomize gender (50% female, 50% male based on typical flag football)
            gender = Gender.FEMALE if random.random() < 0.5 else Gender.MALE
            
            # Generate random team IDs
            team1_id = random.randint(50000, 59999)
            team2_id = random.randint(50000, 59999)
            while team2_id == team1_id:
                team2_id = random.randint(50000, 59999)
            
            game_config = {
                'game_id': game_id,
                'gender': gender,
                'team1_id': team1_id,
                'team2_id': team2_id
            }
            
            plays = self.generate_single_game(game_config)
            if plays:
                all_games.append(plays)
                self.logger.info(f"Generated game {game_id}: {len(plays)} plays")
            
            # Progress update
            if (i + 1) % 10 == 0:
                self.logger.info(f"Progress: {i + 1}/{num_games} games completed")
        
        return all_games
    
    def generate_games_parallel(self, num_games: int, start_game_id: int = 90000, max_workers: int = 4) -> List[List[Play]]:
        """Generate games in parallel for faster processing"""
        game_configs = []
        
        for i in range(num_games):
            game_id = start_game_id + i
            gender = Gender.FEMALE if random.random() < 0.7 else Gender.MALE
            
            team1_id = random.randint(50000, 59999)
            team2_id = random.randint(50000, 59999)
            while team2_id == team1_id:
                team2_id = random.randint(50000, 59999)
            
            game_configs.append({
                'game_id': game_id,
                'gender': gender,
                'team1_id': team1_id,
                'team2_id': team2_id
            })
        
        all_games = []
        completed_count = 0
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            # Submit all jobs
            future_to_config = {
                executor.submit(self.generate_single_game, config): config 
                for config in game_configs
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_config):
                config = future_to_config[future]
                try:
                    plays = future.result()
                    if plays:
                        all_games.append(plays)
                        completed_count += 1
                        self.logger.info(f"Completed game {config['game_id']}: {len(plays)} plays")
                    
                    if completed_count % 10 == 0:
                        self.logger.info(f"Progress: {completed_count}/{num_games} games completed")
                        
                except Exception as e:
                    self.logger.error(f"Game {config['game_id']} failed: {str(e)}")
        
        return all_games
    
    def save_games_to_csv(self, all_games: List[List[Play]], filename: str = None) -> str:
        """Save all generated games to a single CSV file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"flag_football_games_{timestamp}.csv"
        
        filepath = os.path.join(self.output_dir, filename)
        
        # Flatten all plays from all games
        all_plays = []
        for game_plays in all_games:
            all_plays.extend(game_plays)
        
        # Write to CSV
        with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'gender', 'game_id', 'half', 'drive_id', 'play_id', 'posteam_id',
                'down', 'yardline_50', 'yards_to_go', 'play_result', 'yards_gained',
                'air_yards', 'yards_after_catch', 'first_down', 'touchdown', 'posteam_score'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for play in all_plays:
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
        
        self.logger.info(f"Saved {len(all_plays)} plays from {len(all_games)} games to {filepath}")
        return filepath
    
    def save_games_separate(self, all_games: List[List[Play]], prefix: str = "game") -> List[str]:
        """Save each game to a separate CSV file"""
        filepaths = []
        
        for i, game_plays in enumerate(all_games):
            if not game_plays:
                continue
                
            game_id = game_plays[0].game_id
            filename = f"{prefix}_{game_id}.csv"
            filepath = os.path.join(self.output_dir, filename)
            
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = [
                    'gender', 'game_id', 'half', 'drive_id', 'play_id', 'posteam_id',
                    'down', 'yardline_50', 'yards_to_go', 'play_result', 'yards_gained',
                    'air_yards', 'yards_after_catch', 'first_down', 'touchdown', 'posteam_score'
                ]
                
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                for play in game_plays:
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
            
            filepaths.append(filepath)
        
        self.logger.info(f"Saved {len(all_games)} games as separate files")
        return filepaths
    
    def generate_bulk_dataset(self, num_games: int, parallel: bool = False, 
                            single_file: bool = True, start_game_id: int = 90000) -> Dict:
        """Main method to generate bulk dataset"""
        self.logger.info(f"Starting bulk generation of {num_games} games")
        start_time = datetime.now()
        
        # Generate games
        if parallel and num_games >= 10:
            self.logger.info("Using parallel processing")
            all_games = self.generate_games_parallel(num_games, start_game_id)
        else:
            self.logger.info("Using sequential processing")
            all_games = self.generate_games_batch(num_games, start_game_id)
        
        # Calculate statistics
        total_plays = sum(len(game) for game in all_games)
        avg_plays_per_game = total_plays / len(all_games) if all_games else 0
        
        # Save results
        if single_file:
            main_filepath = self.save_games_to_csv(all_games)
            separate_files = []
        else:
            separate_files = self.save_games_separate(all_games)
            main_filepath = None
        
        # Generate summary
        end_time = datetime.now()
        duration = end_time - start_time
        
        summary = {
            'num_games_generated': len(all_games),
            'num_games_requested': num_games,
            'total_plays': total_plays,
            'avg_plays_per_game': avg_plays_per_game,
            'generation_time': duration.total_seconds(),
            'main_file': main_filepath,
            'separate_files': separate_files[:5] if separate_files else [],  # Show first 5
            'start_game_id': start_game_id,
            'end_game_id': start_game_id + num_games - 1
        }
        
        self.logger.info(f"Bulk generation completed in {duration}")
        self.logger.info(f"Generated {len(all_games)} games with {total_plays} total plays")
        self.logger.info(f"Average {avg_plays_per_game:.1f} plays per game")
        
        return summary

def main():
    """Example usage"""
    generator = BulkGameGenerator("output")
    
    # Generate 50 games as example
    summary = generator.generate_bulk_dataset(
        num_games=50,
        parallel=True,
        single_file=True,
        start_game_id=90000
    )
    
    print("\n=== GENERATION SUMMARY ===")
    for key, value in summary.items():
        print(f"{key}: {value}")

if __name__ == "__main__":
    main()