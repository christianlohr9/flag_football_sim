"""
Analyze real Flag Football data to extract accurate probabilities and distributions
"""

import csv
from collections import defaultdict, Counter
import statistics

def analyze_flag_football_data(csv_path):
    """Analyze real data to extract key statistics"""
    
    plays = []
    with open(csv_path, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            # Apply correct filters: down 1-4, play_type==pass, safety==0, no sacks/interceptions for offensive stats
            try:
                down = int(row.get('down', 0)) if row.get('down', '').isdigit() else 0
                safety = int(row.get('safety', 0)) if row.get('safety', '').isdigit() else 0
                play_type = row.get('play_type', '')
                play_result = row.get('play_result', '')
                
                # Filter criteria
                valid_down = 1 <= down <= 4
                valid_play_type = play_type == 'pass'
                no_safety = safety == 0
                valid_result = play_result in ['complete', 'incomplete']  # Only pure offensive pass outcomes
                has_data = (row.get('air_yards') != '' and row.get('yards_after_catch') != '')
                
                if valid_down and valid_play_type and no_safety and valid_result and has_data:
                    plays.append(row)
                    
            except (ValueError, TypeError):
                continue
    
    print(f"Total analyzable plays: {len(plays)}")
    
    # Gender-specific analysis
    gender_stats = {}
    
    for gender in ['1', '2']:  # 1=Male, 2=Female
        gender_plays = [p for p in plays if p['gender'] == gender]
        if not gender_plays:
            continue
            
        print(f"\n=== {'MALE' if gender == '1' else 'FEMALE'} STATISTICS ===")
        print(f"Total plays: {len(gender_plays)}")
        
        # Play type distribution
        play_types = Counter(p['play_result'] for p in gender_plays)
        total_plays = len(gender_plays)
        
        print("\nPlay Type Distribution:")
        for play_type, count in play_types.items():
            pct = (count / total_plays) * 100
            print(f"  {play_type}: {count} ({pct:.1f}%)")
        
        # Pass-specific analysis
        pass_plays = [p for p in gender_plays if p['play_result'] in ['complete', 'incomplete', 'intercepted']]
        complete_passes = [p for p in pass_plays if p['play_result'] == 'complete']
        
        if pass_plays:
            completion_rate = len(complete_passes) / len(pass_plays)
            print(f"\nCompletion Rate: {completion_rate:.3f} ({len(complete_passes)}/{len(pass_plays)})")
        
        # Yards analysis - only for completed passes to get true offensive production
        yards_data = []
        air_yards_data = []
        yac_data = []
        
        for play in gender_plays:
            try:
                # Only analyze completed passes for accurate air yards + YAC relationship
                if play['play_result'] == 'complete':
                    air_yards = int(play['air_yards']) if play['air_yards'] else 0
                    yac = int(play['yards_after_catch']) if play['yards_after_catch'] else 0
                    total_yards = air_yards + yac
                    
                    yards_data.append(total_yards)
                    air_yards_data.append(air_yards)
                    yac_data.append(yac)
                    
            except (ValueError, TypeError):
                continue
        
        if yards_data:
            avg_total_yards = statistics.mean(yards_data)
            avg_air_yards = statistics.mean(air_yards_data)
            avg_yac = statistics.mean(yac_data)
            
            print(f"Average Total Yards (completions): {avg_total_yards:.2f}")
            print(f"Average Air Yards (completions): {avg_air_yards:.2f}")
            print(f"Average YAC (completions): {avg_yac:.2f}")
            print(f"Verification: Air + YAC = {avg_air_yards + avg_yac:.2f} (should match total)")
            print(f"Median Yards Gained: {statistics.median(yards_data):.1f}")
        
        # Pass depth analysis for completed passes
        if complete_passes:
            short_passes = []
            medium_passes = []
            deep_passes = []
            
            for play in complete_passes:
                try:
                    air_yards = int(play['air_yards']) if play['air_yards'] else 0
                    if air_yards <= 5:
                        short_passes.append(play)
                    elif air_yards <= 15:
                        medium_passes.append(play)
                    else:
                        deep_passes.append(play)
                except (ValueError, TypeError):
                    short_passes.append(play)  # Default to short if unclear
            
            total_complete = len(complete_passes)
            if total_complete > 0:
                print(f"\nPass Depth Distribution (Completed Passes):")
                print(f"  Short (0-5 air yards): {len(short_passes)} ({len(short_passes)/total_complete*100:.1f}%)")
                print(f"  Medium (6-15 air yards): {len(medium_passes)} ({len(medium_passes)/total_complete*100:.1f}%)")
                print(f"  Deep (15+ air yards): {len(deep_passes)} ({len(deep_passes)/total_complete*100:.1f}%)")
        
        gender_stats[gender] = {
            'total_plays': len(gender_plays),
            'play_distribution': play_types,
            'completion_rate': completion_rate if pass_plays else 0,
            'avg_yards': statistics.mean(yards_data) if yards_data else 0,
            'avg_air_yards': statistics.mean(air_yards_data) if air_yards_data else 0,
            'avg_yac': statistics.mean(yac_data) if yac_data else 0
        }
    
    # Drive analysis
    print(f"\n=== DRIVE ANALYSIS ===")
    drives = defaultdict(list)
    
    for play in plays:
        drive_key = (play['game_id'], play['drive_id'])
        drives[drive_key].append(play)
    
    drive_lengths = [len(plays_in_drive) for plays_in_drive in drives.values()]
    touchdown_drives = 0
    
    for drive_plays in drives.values():
        if any(p['touchdown'] == '1' for p in drive_plays):
            touchdown_drives += 1
    
    print(f"Total drives: {len(drives)}")
    print(f"Average drive length: {statistics.mean(drive_lengths):.2f} plays")
    print(f"Median drive length: {statistics.median(drive_lengths):.1f} plays")
    print(f"TD drives: {touchdown_drives} ({touchdown_drives/len(drives)*100:.1f}%)")
    
    # Down conversion analysis
    print(f"\n=== DOWN CONVERSION ANALYSIS ===")
    fourth_downs = [p for p in plays if p['down'] == '4']
    successful_fourth_downs = [p for p in fourth_downs if p['first_down'] == '1' or p['touchdown'] == '1']
    
    if fourth_downs:
        fourth_down_success = len(successful_fourth_downs) / len(fourth_downs)
        print(f"4th Down Success Rate: {fourth_down_success:.3f} ({len(successful_fourth_downs)}/{len(fourth_downs)})")
    
    return gender_stats

def main():
    stats = analyze_flag_football_data('/Users/clohr/Documents/flag_football_sim/data/games_plays.csv')
    print("\n=== SUMMARY FOR SIMULATION ===")
    for gender, data in stats.items():
        gender_name = "MALE" if gender == '1' else "FEMALE"
        print(f"{gender_name}:")
        print(f"  Completion Rate: {data['completion_rate']:.3f}")
        print(f"  Avg Yards: {data['avg_yards']:.2f}")
        print(f"  Avg Air Yards: {data['avg_air_yards']:.2f}")
        print(f"  Avg YAC: {data['avg_yac']:.2f}")

if __name__ == "__main__":
    main()