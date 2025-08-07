"""
Evaluation and Tuning Framework for Flag Football Simulator
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import matplotlib.pyplot as plt
import seaborn as sns

class SimulationEvaluator:
    """Framework for evaluating and tuning simulation accuracy"""
    
    def __init__(self, real_data_path: str):
        """Initialize with real game data for comparison"""
        self.real_data = pd.read_csv(real_data_path, delimiter=';')
        self.target_stats = self._calculate_target_stats()
    
    def _calculate_target_stats(self) -> Dict:
        """Calculate key statistics from real data"""
        stats = {}
        
        # Filter for actual plays (not penalties, etc.)
        play_data = self.real_data[
            self.real_data['play_result'].isin(['complete', 'incomplete', 'rush', 'intercepted', 'sack'])
        ].copy()
        
        # Gender-specific statistics
        for gender in [1, 2]:
            gender_data = play_data[play_data['gender'] == gender]
            
            # Completion percentage (passes only)
            pass_data = gender_data[gender_data['play_result'].isin(['complete', 'incomplete', 'intercepted'])]
            completion_pct = len(pass_data[pass_data['play_result'] == 'complete']) / len(pass_data) if len(pass_data) > 0 else 0
            
            # Average yards gained
            avg_yards = gender_data['yards_gained'].mean() if len(gender_data) > 0 else 0
            
            # Air yards and YAC for completed passes
            complete_passes = gender_data[gender_data['play_result'] == 'complete']
            avg_air_yards = complete_passes['air_yards'].mean() if len(complete_passes) > 0 else 0
            avg_yac = complete_passes['yards_after_catch'].mean() if len(complete_passes) > 0 else 0
            
            stats[f'gender_{gender}'] = {
                'completion_pct': completion_pct,
                'avg_yards_gained': avg_yards,
                'avg_air_yards': avg_air_yards,
                'avg_yards_after_catch': avg_yac,
                'play_count': len(gender_data)
            }
        
        return stats
    
    def evaluate_simulation(self, simulated_data: pd.DataFrame) -> Dict:
        """Evaluate how well simulation matches real data statistics"""
        results = {}
        
        for gender in [1, 2]:
            sim_gender_data = simulated_data[simulated_data['gender'] == gender]
            target = self.target_stats[f'gender_{gender}']
            
            if len(sim_gender_data) == 0:
                continue
            
            # Calculate simulated statistics
            pass_data = sim_gender_data[sim_gender_data['play_result'].isin(['complete', 'incomplete', 'intercepted'])]
            sim_completion_pct = len(pass_data[pass_data['play_result'] == 'complete']) / len(pass_data) if len(pass_data) > 0 else 0
            sim_avg_yards = sim_gender_data['yards_gained'].mean()
            
            complete_passes = sim_gender_data[sim_gender_data['play_result'] == 'complete']
            sim_avg_air_yards = complete_passes['air_yards'].mean() if len(complete_passes) > 0 else 0
            sim_avg_yac = complete_passes['yards_after_catch'].mean() if len(complete_passes) > 0 else 0
            
            # Calculate differences
            results[f'gender_{gender}'] = {
                'completion_pct_diff': abs(sim_completion_pct - target['completion_pct']),
                'avg_yards_diff': abs(sim_avg_yards - target['avg_yards_gained']),
                'air_yards_diff': abs(sim_avg_air_yards - target['avg_air_yards']),
                'yac_diff': abs(sim_avg_yac - target['avg_yards_after_catch']),
                'simulated_values': {
                    'completion_pct': sim_completion_pct,
                    'avg_yards_gained': sim_avg_yards,
                    'avg_air_yards': sim_avg_air_yards,
                    'avg_yards_after_catch': sim_avg_yac
                },
                'target_values': target
            }
        
        return results
    
    def generate_tuning_recommendations(self, evaluation_results: Dict) -> Dict:
        """Generate recommendations for tuning simulation parameters"""
        recommendations = {}
        
        for gender_key, results in evaluation_results.items():
            gender = gender_key.split('_')[1]
            recs = []
            
            # Check completion percentage
            if results['completion_pct_diff'] > 0.05:
                if results['simulated_values']['completion_pct'] < results['target_values']['completion_pct']:
                    recs.append(f"Increase completion percentage for gender {gender}")
                else:
                    recs.append(f"Decrease completion percentage for gender {gender}")
            
            # Check average yards
            if results['avg_yards_diff'] > 0.5:
                if results['simulated_values']['avg_yards_gained'] < results['target_values']['avg_yards_gained']:
                    recs.append(f"Increase average yards gained for gender {gender}")
                else:
                    recs.append(f"Decrease average yards gained for gender {gender}")
            
            # Check air yards
            if results['air_yards_diff'] > 0.3:
                if results['simulated_values']['avg_air_yards'] < results['target_values']['avg_air_yards']:
                    recs.append(f"Increase air yards for gender {gender}")
                else:
                    recs.append(f"Decrease air yards for gender {gender}")
            
            recommendations[gender_key] = recs
        
        return recommendations
    
    def print_evaluation_report(self, evaluation_results: Dict):
        """Print a comprehensive evaluation report"""
        print("=== SIMULATION EVALUATION REPORT ===\n")
        
        for gender_key, results in evaluation_results.items():
            gender = "Male" if gender_key.split('_')[1] == '1' else "Female"
            print(f"--- {gender} Statistics ---")
            print(f"Completion %: {results['simulated_values']['completion_pct']:.3f} (target: {results['target_values']['completion_pct']:.3f}) - Diff: {results['completion_pct_diff']:.3f}")
            print(f"Avg Yards: {results['simulated_values']['avg_yards_gained']:.2f} (target: {results['target_values']['avg_yards_gained']:.2f}) - Diff: {results['avg_yards_diff']:.2f}")
            print(f"Air Yards: {results['simulated_values']['avg_air_yards']:.2f} (target: {results['target_values']['avg_air_yards']:.2f}) - Diff: {results['air_yards_diff']:.2f}")
            print(f"YAC: {results['simulated_values']['avg_yards_after_catch']:.2f} (target: {results['target_values']['avg_yards_after_catch']:.2f}) - Diff: {results['yac_diff']:.2f}")
            print()
        
        # Generate recommendations
        recommendations = self.generate_tuning_recommendations(evaluation_results)
        print("=== TUNING RECOMMENDATIONS ===")
        for gender_key, recs in recommendations.items():
            if recs:
                gender = "Male" if gender_key.split('_')[1] == '1' else "Female"
                print(f"{gender}:")
                for rec in recs:
                    print(f"  - {rec}")
            print()

def main():
    """Example usage"""
    # This would typically be run after generating simulation data
    evaluator = SimulationEvaluator('/Users/clohr/Documents/flag_football_sim/data/pbp_wc24_static.csv')
    
    # Print target statistics from real data
    print("Target Statistics from Real Data:")
    for gender_key, stats in evaluator.target_stats.items():
        gender = "Male" if gender_key.split('_')[1] == '1' else "Female"
        print(f"{gender}: {stats}")
    print()

if __name__ == "__main__":
    main()