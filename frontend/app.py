"""
Flask web application for Delivery Environment Dashboard.
"""
import os
import json
import time
from typing import Dict, Any, List, Optional
from pathlib import Path

from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS

# Add parent directory to path for imports
import sys
sys.path.append(str(Path(__file__).parent.parent))

from models import DeliveryCase, ActionType, DifficultyLevel
from env.delivery_env import DeliveryEnv
from grader.evaluator import DeliveryEvaluator
from scripts.baseline import OpenAIBaselineAgent


app = Flask(__name__)
CORS(app)

# Global variables
env = DeliveryEnv()
evaluator = DeliveryEvaluator()
current_agent = None
evaluation_results = []


@app.route('/')
def index():
    """Main dashboard page."""
    return render_template('index.html')


@app.route('/api/cases')
def get_cases():
    """Get all cases with optional filtering."""
    difficulty_filter = request.args.get('difficulty', 'all')
    search_term = request.args.get('search', '').lower()
    
    all_cases = env.get_all_cases()
    
    # Filter by difficulty
    if difficulty_filter != 'all':
        all_cases = [case for case in all_cases if case.difficulty.value == difficulty_filter]
    
    # Filter by search term
    if search_term:
        all_cases = [
            case for case in all_cases 
            if search_term in case.case_id.lower() or 
               search_term in case.complaint_description.lower()
        ]
    
    # Convert to dict for JSON response
    cases_data = []
    for case in all_cases:
        case_dict = {
            'case_id': case.case_id,
            'order_value': case.order_value,
            'item_type': case.item_type.value,
            'location_type': case.location_type.value,
            'difficulty': case.difficulty.value,
            'complaint_description': case.complaint_description,
            'trust_score': case.trust_score,
            'refund_count': case.refund_count,
            'complaint_delay': case.complaint_delay,
            'otp_verified': case.otp_verified,
            'delivery_photo': case.delivery_photo,
            'gps_confirmed': case.gps_confirmed,
            'correct_action': case.correct_action.value
        }
        cases_data.append(case_dict)
    
    return jsonify({
        'cases': cases_data,
        'total_count': len(cases_data)
    })


@app.route('/api/case/<case_id>')
def get_case_details(case_id):
    """Get detailed information for a specific case."""
    case = env.get_case_by_id(case_id)
    
    if not case:
        return jsonify({'error': 'Case not found'}), 404
    
    case_dict = {
        'case_id': case.case_id,
        'order_value': case.order_value,
        'item_type': case.item_type.value,
        'location_type': case.location_type.value,
        'difficulty': case.difficulty.value,
        'complaint_description': case.complaint_description,
        'trust_score': case.trust_score,
        'refund_count': case.refund_count,
        'complaint_delay': case.complaint_delay,
        'otp_verified': case.otp_verified,
        'delivery_photo': case.delivery_photo,
        'gps_confirmed': case.gps_confirmed,
        'correct_action': case.correct_action.value,
        'customer_age_months': case.customer_age_months,
        'previous_complaints': case.previous_complaints,
        'delivery_partner_rating': case.delivery_partner_rating
    }
    
    return jsonify(case_dict)


@app.route('/api/evaluate', methods=['POST'])
def evaluate_case():
    """Evaluate a single case with the current agent."""
    data = request.get_json()
    case_id = data.get('case_id')
    
    if not case_id:
        return jsonify({'error': 'Case ID required'}), 400
    
    if not current_agent:
        return jsonify({'error': 'No agent configured'}), 400
    
    try:
        # Run evaluation
        observation = env.reset(case_id=case_id)
        action = current_agent.get_action(observation)
        observation, reward, done, info = env.step(action)
        
        # Get case details
        case = env.get_case_by_id(case_id)
        
        result = {
            'case_id': case_id,
            'action_taken': action.action.value,
            'correct_action': case.correct_action.value,
            'action_correct': action.action.value == case.correct_action.value,
            'reward': reward,
            'reason': action.reason,
            'message': action.message,
            'case_details': {
                'order_value': case.order_value,
                'difficulty': case.difficulty.value,
                'trust_score': case.trust_score
            }
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/batch-evaluate', methods=['POST'])
def batch_evaluate():
    """Evaluate multiple cases."""
    data = request.get_json()
    case_ids = data.get('case_ids', [])
    sample_size = data.get('sample_size', None)
    
    if not current_agent:
        return jsonify({'error': 'No agent configured'}), 400
    
    try:
        # Get cases to evaluate
        if case_ids:
            cases = [env.get_case_by_id(case_id) for case_id in case_ids]
            cases = [case for case in cases if case is not None]
        else:
            all_cases = env.get_all_cases()
            if sample_size:
                cases = all_cases[:sample_size]
            else:
                cases = all_cases
        
        # Run evaluation
        start_time = time.time()
        metrics = evaluator.evaluate_agent(
            current_agent.get_action, 
            env, 
            cases, 
            f"web_evaluation_{int(start_time)}"
        )
        evaluation_time = time.time() - start_time
        
        # Store results
        result = {
            'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
            'evaluation_time': evaluation_time,
            'total_cases': len(cases),
            'metrics': metrics.dict(),
            'agent_stats': current_agent.get_statistics()
        }
        
        global evaluation_results
        evaluation_results.append(result)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/agent/configure', methods=['POST'])
def configure_agent():
    """Configure the evaluation agent."""
    data = request.get_json()
    model_name = data.get('model_name', 'gpt-3.5-turbo')
    temperature = data.get('temperature', 0.0)
    api_key = data.get('api_key')
    
    try:
        global current_agent
        current_agent = OpenAIBaselineAgent(
            model_name=model_name,
            temperature=temperature,
            api_key=api_key
        )
        
        return jsonify({
            'status': 'success',
            'agent_config': {
                'model_name': model_name,
                'temperature': temperature,
                'openai_available': current_agent.openai_available
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/agent/status')
def get_agent_status():
    """Get current agent status."""
    if not current_agent:
        return jsonify({
            'configured': False,
            'message': 'No agent configured'
        })
    
    return jsonify({
        'configured': True,
        'model_name': current_agent.model_name,
        'temperature': current_agent.temperature,
        'openai_available': current_agent.openai_available,
        'statistics': current_agent.get_statistics()
    })


@app.route('/api/results')
def get_evaluation_results():
    """Get recent evaluation results."""
    return jsonify({
        'results': evaluation_results[-10:],  # Last 10 results
        'total_count': len(evaluation_results)
    })


@app.route('/api/stats')
def get_dataset_stats():
    """Get dataset statistics."""
    stats = env.get_dataset_stats()
    return jsonify(stats)


@app.route('/api/export/results')
def export_results():
    """Export evaluation results as JSON."""
    if not evaluation_results:
        return jsonify({'error': 'No results to export'}), 400
    
    return jsonify(evaluation_results)


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    # Initialize with default agent
    current_agent = OpenAIBaselineAgent()
    
    # Run the app
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
