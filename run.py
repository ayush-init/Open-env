#!/usr/bin/env python3
"""
Startup script for Delivery Environment Dashboard.
"""
import os
import sys
import argparse
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))


def main():
    parser = argparse.ArgumentParser(description='Delivery Environment Dashboard')
    parser.add_argument('--mode', choices=['web', 'baseline', 'demo'], default='web',
                       help='Run mode: web (dashboard), baseline (evaluation), demo (single case)')
    parser.add_argument('--port', type=int, default=5000, help='Port for web server')
    parser.add_argument('--host', default='0.0.0.0', help='Host for web server')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--case-id', help='Case ID for demo mode')
    parser.add_argument('--sample-size', type=int, help='Sample size for baseline evaluation')
    
    args = parser.parse_args()
    
    if args.mode == 'web':
        print(f"Starting Delivery Environment Dashboard on http://{args.host}:{args.port}")
        from frontend.app import app
        app.run(host=args.host, port=args.port, debug=args.debug)
    
    elif args.mode == 'baseline':
        print("Running baseline evaluation...")
        from scripts.baseline import run_baseline_evaluation
        
        results = run_baseline_evaluation(sample_size=args.sample_size)
        print(f"Overall Score: {results['overall_metrics']['overall_score']:.3f}")
    
    elif args.mode == 'demo':
        case_id = args.case_id or "EASY_001"
        print(f"Running demo for case: {case_id}")
        
        from scripts.baseline import run_single_case_demo
        results = run_single_case_demo(case_id)
        
        print(f"Action Correct: {results['action_correct']}")
        print(f"Total Reward: {results['total_reward']:.3f}")


if __name__ == '__main__':
    main()
