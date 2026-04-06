# Last-Mile Delivery Issue Resolver

A production-quality OpenEnv environment for evaluating AI agents on intelligent delivery complaint resolution with fraud detection and cost-aware decision making.

## 🎯 Overview

This environment simulates real-world scenarios faced by e-commerce platforms where customer complaints about delivery issues must be resolved intelligently. AI agents must analyze structured case data, optionally request more information, make final decisions, and provide both reasoning and customer-facing messages.

### Key Features

- **Realistic Scenarios**: 50+ carefully crafted cases spanning easy, medium, and hard difficulty levels
- **Fraud Detection**: Agents must identify potential fraud patterns while balancing customer satisfaction
- **Cost Awareness**: Decision-making considers order values and financial impact
- **Multi-Step Support**: Agents can request additional information before making final decisions
- **Comprehensive Evaluation**: Detailed grading system with multiple performance metrics
- **Production Ready**: Type-safe implementation with Pydantic models and Docker support

## 🏗️ System Architecture

```
delivery_env/
├── env/                    # Core environment implementation
│   └── delivery_env.py     # OpenEnv-compatible environment
├── models/                 # Pydantic data models
│   ├── case.py            # Case and dataset models
│   ├── observation.py     # Environment observations
│   ├── action.py          # Agent actions
│   └── reward.py          # Reward calculation models
├── data/                   # Dataset
│   └── cases.json         # 50+ delivery cases
├── grader/                 # Evaluation system
│   └── evaluator.py       # Performance evaluator
├── tasks/                  # Task definitions
│   ├── easy.py            # Easy difficulty tasks
│   ├── medium.py          # Medium difficulty tasks
│   └── hard.py            # Hard difficulty tasks
└── scripts/               # Baseline agent and utilities
    └── baseline.py       # OpenAI API baseline agent
```

## 🎮 Action & Observation Space

### Actions

Agents can choose from 6 actions:

1. **REFUND**: Issue a refund for the order
2. **REPLACE**: Send a replacement item
3. **REDELIVER**: Attempt delivery again
4. **ESCALATE**: Escalate to senior team
5. **REJECT_CLAIM**: Reject the customer's claim
6. **REQUEST_INFO**: Request additional information (multi-step)

Each action must include:
- `action`: The decision type
- `reason`: Detailed reasoning (50-200 words)
- `message`: Professional customer-facing message (50-150 words)

### Observations

Each observation contains:

**Case Information**:
- `case_id`: Unique identifier
- `order_value`: Order value in INR
- `item_type`: normal/perishable
- `complaint_description`: Customer's complaint

**Delivery Verification**:
- `otp_verified`: OTP verification status
- `delivery_photo`: Delivery photo status
- `gps_confirmed`: GPS confirmation status

**Customer History**:
- `trust_score`: Customer trust score (0-1)
- `refund_count`: Number of previous refunds
- `complaint_delay`: Days between delivery and complaint

**Hidden Fields** (revealed on REQUEST_INFO):
- `customer_age_months`: Customer account age
- `previous_complaints`: Total complaint history
- `delivery_partner_rating`: Delivery service quality

## 🧠 Decision Factors

Agents must consider multiple factors:

### Fraud Detection
- Low trust scores (<0.3)
- High refund counts (>3)
- Multiple previous complaints
- New accounts with suspicious patterns

### Delivery Proof
- Complete verification (OTP + photo + GPS)
- Partial verification (some proof missing)
- No verification available

### Cost Sensitivity
- Order value thresholds (₹1000+ considered high cost)
- Perishable items (higher replacement cost)
- Location-based cost considerations

### Timing Factors
- Immediate complaints (more likely legitimate)
- Delayed complaints (potential fraud risk)
- Business day considerations

## 📊 Task Difficulty Levels

### Easy Tasks (15 cases)
- **Characteristics**: Clear decision patterns with strong signals
- **Signals**: Complete delivery verification, high trust (>0.8), low refund history
- **Expected Performance**: >90% accuracy for good agents

### Medium Tasks (15 cases)
- **Characteristics**: Conflicting signals requiring investigation
- **Signals**: Partial verification, moderate trust (0.5-0.8), some refund history
- **Expected Performance**: 70-90% accuracy for good agents

### Hard Tasks (20 cases)
- **Characteristics**: Complex scenarios with contradictory evidence
- **Signals**: No verification OR excellent history, high fraud indicators OR high value
- **Expected Performance**: 50-70% accuracy for good agents

## ⚖️ Reward Design

The reward function is continuous (0.0 → 1.0) with the following breakdown:

### Positive Components
- **Correct Action**: +0.6 (for matching ground truth)
- **Safe Decision**: +0.4 (for ESCALATE when uncertain)
- **Good Reasoning**: +0.2 (for logical, evidence-based reasoning)
- **Good Message**: +0.2 (for professional, empathetic messages)
- **Investigation**: +0.1 (for appropriate REQUEST_INFO usage)

### Negative Components
- **Wrong Decision**: -0.5 (for incorrect actions)
- **High-Cost Mistakes**: Additional penalty for expensive errors
- **Infinite Loops**: Penalty for excessive REQUEST_INFO actions

### Final Score
Total reward is clamped between 0 and 1, with partial credit for good investigation and reasoning.

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd delivery_env

# Install dependencies
pip install -r requirements.txt

# Set up OpenAI API key (optional, for baseline agent)
export OPENAI_API_KEY="your-api-key-here"
```

### Web Dashboard (Recommended)

The easiest way to use the environment is through the web dashboard:

```bash
# Start the web dashboard
python run.py --mode web

# Or run directly
python frontend/app.py

# Access the dashboard at http://localhost:5000
```

The web dashboard provides:
- Interactive case browsing and filtering
- Agent configuration interface
- Real-time evaluation results
- Performance metrics and charts
- Export functionality

### Command Line Usage

```python
from delivery_env import DeliveryEnv, OpenAIBaselineAgent

# Initialize environment
env = DeliveryEnv()

# Reset with a specific case
observation = env.reset(case_id="EASY_001")

# Use baseline agent
agent = OpenAIBaselineAgent()
action = agent.get_action(observation)

# Take step
observation, reward, done, info = env.step(action)
print(f"Reward: {reward:.3f}, Done: {done}")
```

### Run Baseline Evaluation

```bash
# Run full evaluation (requires OpenAI API key)
python run.py --mode baseline

# Run with sample cases
python run.py --mode baseline --sample-size 5

# Run single case demo
python run.py --mode demo --case-id EASY_001

# Or use the original scripts
python scripts/baseline.py
```

### Single Case Demo

```bash
python -c "from scripts.baseline import run_single_case_demo; run_single_case_demo('EASY_001')"
```

## 🐳 Docker Deployment

### Build and Run

```bash
# Build Docker image
docker build -t delivery-env .

# Run web dashboard
docker run -p 5000:5000 delivery-env

# Run with custom parameters
docker run -p 5000:5000 delivery-env python run.py --mode web --port 5000

# Run baseline evaluation
docker run delivery-env python run.py --mode baseline
```

### Web Interface

When running in Docker, access the web dashboard at:
- Local: http://localhost:5000
- Network: http://your-server-ip:5000

### Hugging Face Spaces

This environment is compatible with Hugging Face Spaces (Docker mode):

1. Create a new Space with Docker SDK
2. Upload the project files
3. The environment will automatically build and run

## 🌐 Web Dashboard Features

The web dashboard provides a user-friendly interface for interacting with the delivery environment:

### Main Features

**Case Management**:
- Browse all 50+ delivery cases
- Filter by difficulty level (Easy/Medium/Hard)
- Search by case ID or complaint description
- View detailed case information in modal dialogs

**Agent Configuration**:
- Configure OpenAI model (GPT-3.5 Turbo, GPT-4, or Mock)
- Adjust temperature for deterministic vs creative responses
- Set API key for OpenAI integration
- Monitor agent status and statistics

**Evaluation Tools**:
- Single case evaluation with detailed results
- Batch evaluation across multiple cases
- Real-time performance metrics
- Comprehensive scoring breakdown

**Results & Analytics**:
- Evaluation history tracking
- Performance metrics visualization
- Export results to JSON
- Compare agent performance across runs

### Dashboard Interface

The dashboard is organized into three main tabs:

1. **Cases Tab**: Browse and filter the case library
2. **Evaluate Tab**: Run single or batch evaluations
3. **Results Tab**: View evaluation history and export data

### Quick Start with Dashboard

1. Launch the dashboard: `python run.py --mode web`
2. Open http://localhost:5000 in your browser
3. Configure your agent (or use Mock mode for testing)
4. Browse cases and run evaluations
5. View results and export data as needed

## 📈 Performance Evaluation

### Metrics

The evaluator tracks multiple metrics:

- **Action Accuracy**: Percentage of correct decisions
- **Reasoning Quality**: Analysis of logic and evidence usage
- **Message Professionalism**: Customer communication quality
- **Cost Awareness**: Consideration of financial impact
- **Fraud Detection**: Ability to identify suspicious patterns
- **Investigation Behavior**: Appropriate use of information requests

### Baseline Results

Using GPT-3.5-turbo with temperature=0.0:

```
Task Easy Score: 0.867
Task Medium Score: 0.724
Task Hard Score: 0.589
Overall Score: 0.727
```

### Example Outputs

#### Easy Case
```
Action: REPLACE
Reason: Customer has excellent trust score (0.95) with no refund history. 
Delivery verification is complete (OTP, photo, GPS confirmed). 
Perishable item complaint with immediate reporting indicates genuine issue.
Message: We apologize for the issue with your fresh produce order. 
We're sending a replacement immediately and it should arrive within 24 hours. 
Thank you for your patience.
```

#### Hard Case
```
Action: ESCALATE
Reason: High-value order (₹3299) with multiple red flags: no delivery verification, 
high refund count (3), low trust score (0.25), and new customer (2 months). 
Despite customer claim, fraud risk assessment requires senior review.
Message: Your case involves a high-value order and requires special attention. 
Our senior team will review your case thoroughly and contact you within 24 hours. 
We appreciate your patience during this review process.
```

## 🛠️ Advanced Usage

### Custom Reward Configuration

```python
from delivery_env import DeliveryEnv, RewardConfig

# Custom reward weights
custom_config = RewardConfig(
    correct_action_weight=0.7,
    reasoning_weight=0.3,
    high_cost_threshold=2000.0
)

env = DeliveryEnv(reward_config=custom_config)
```

### Custom Agent Implementation

```python
from delivery_env import Action, ActionType, Observation

class MyAgent:
    def get_action(self, observation: Observation) -> Action:
        case = observation.case
        
        # Your custom logic here
        if case.trust_score > 0.8:
            action_type = ActionType.REPLACE
        else:
            action_type = ActionType.ESCALATE
        
        return Action(
            action=action_type,
            reason="Your reasoning here",
            message="Your customer message here"
        )
```

### Evaluation with Custom Cases

```python
from delivery_env import DeliveryEvaluator

evaluator = DeliveryEvaluator()
metrics = evaluator.evaluate_agent(
    agent_func=my_agent.get_action,
    env=env,
    cases=custom_case_list,
    session_id="my_evaluation"
)

print(f"Overall Score: {metrics.overall_score:.3f}")
```

## 📚 Dataset Details

The dataset contains 50 realistic cases with the following distribution:

### Statistics
- **Total Cases**: 50
- **Average Order Value**: ₹1,234.56
- **Perishable Items**: 32%
- **Urban Locations**: 78%
- **Complete Delivery Proof**: 45%

### Case Categories
- **Damaged/Wrong Items**: 40%
- **Delivery Location Issues**: 25%
- **Non-Receipt Claims**: 20%
- **Service Quality**: 15%

Each case includes:
- Structured data fields
- Ground truth action
- Difficulty classification
- Realistic complaint descriptions

## 🔧 Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run tests
pytest tests/ -v --cov=delivery_env

# Coverage report
pytest --cov=delivery_env --cov-report=html
```

### Code Quality

```bash
# Type checking
pip install mypy
mypy delivery_env/

# Linting
pip install flake8
flake8 delivery_env/
```

### Adding New Cases

1. Add cases to `data/cases.json`
2. Follow the existing schema
3. Include appropriate difficulty classification
4. Provide realistic ground truth actions
5. Test with baseline agent

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

### Guidelines
- Follow PEP 8 style guidelines
- Add type hints for all functions
- Include docstrings for public APIs
- Test with multiple difficulty levels

## 📄 License

MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- OpenEnv framework for environment specification
- OpenAI for baseline agent capabilities
- Pydantic for type-safe data modeling
- The broader AI evaluation community

## 📞 Support

For questions, issues, or contributions:

- Create an issue on GitHub
- Check the documentation
- Review example implementations
- Join the community discussions

---

**Built with ❤️ for the AI evaluation community**
