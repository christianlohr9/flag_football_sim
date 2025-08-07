#!/usr/bin/env python3
"""
Command-line interface for bulk Flag Football game generation
"""

import argparse
import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from simulators.bulk_generator import BulkGameGenerator

def main():
    parser = argparse.ArgumentParser(description='Generate bulk Flag Football training data')
    parser.add_argument('num_games', type=int, help='Number of games to generate')
    parser.add_argument('--parallel', action='store_true', help='Use parallel processing')
    parser.add_argument('--separate-files', action='store_true', help='Save each game to separate file')
    parser.add_argument('--output-dir', default='output', help='Output directory (default: output)')
    parser.add_argument('--start-id', type=int, default=90000, help='Starting game ID (default: 90000)')
    
    args = parser.parse_args()
    
    # Validate arguments
    if args.num_games <= 0:
        print("Error: Number of games must be positive")
        sys.exit(1)
    
    print(f"🏈 Flag Football Bulk Generator")
    print(f"Generating {args.num_games} games...")
    print(f"Output directory: {args.output_dir}")
    print(f"Starting game ID: {args.start_id}")
    print(f"Parallel processing: {'Yes' if args.parallel else 'No'}")
    print(f"File format: {'Separate files' if args.separate_files else 'Single file'}")
    print("-" * 50)
    
    # Create generator and run
    generator = BulkGameGenerator(args.output_dir)
    
    summary = generator.generate_bulk_dataset(
        num_games=args.num_games,
        parallel=args.parallel,
        single_file=not args.separate_files,
        start_game_id=args.start_id
    )
    
    print("\n🎉 Generation Complete!")
    print("=" * 50)
    print(f"✅ Games generated: {summary['num_games_generated']}/{summary['num_games_requested']}")
    print(f"📊 Total plays: {summary['total_plays']:,}")
    print(f"📈 Avg plays per game: {summary['avg_plays_per_game']:.1f}")
    print(f"⏱️  Generation time: {summary['generation_time']:.1f} seconds")
    
    if summary['main_file']:
        print(f"📁 Main file: {summary['main_file']}")
    
    if summary['separate_files']:
        print(f"📁 Separate files: {len(summary['separate_files'])} files created")
    
    print(f"🎮 Game ID range: {summary['start_game_id']}-{summary['end_game_id']}")

if __name__ == "__main__":
    main()