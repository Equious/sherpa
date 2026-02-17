#!/usr/bin/env python3
"""Quick test script for API"""
import asyncio
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.insert(0, os.path.dirname(__file__))

from app.engines.scoring import ScoringEngine
from app.engines.data import DataEngine
from app.engines.conversation import ConversationEngine
from app.models.dataset import ConversationState
import pandas as pd
import json

async def test():
    # Load test config
    with open('../configs/test.json', 'r') as f:
        config = json.load(f)

    # Load small test dataset
    df = pd.read_csv('../data/test-sample.csv')
    print(f"✓ Loaded {len(df)} test applications")

    # Score (should be instant with small dataset)
    api_key = os.getenv('ANTHROPIC_API_KEY', 'test-key')
    scoring_engine = ScoringEngine(config, api_key)

    print("🔍 Scoring test dataset...")
    scored_df = scoring_engine.score_dataset(df, use_cache=True)
    print(f"✓ Scored {len(scored_df)} applications")

    # Show score summary
    print("\nScore Summary:")
    for criterion in config['criteria']:
        cid = criterion['id']
        col = f'score_{cid}'
        if col in scored_df.columns:
            mean_score = scored_df[col].mean()
            print(f"  {cid}: {mean_score:.2f}")

    print(f"\nTotal scores range: {scored_df['total_score'].min():.2f} - {scored_df['total_score'].max():.2f}")
    print(f"Mean: {scored_df['total_score'].mean():.2f}")

    # Test data engine
    data_engine = DataEngine(scored_df, config)
    stats = data_engine.get_stats()
    print(f"\n✓ Data engine working")
    print(f"  Current count: {stats.current_count}")
    print(f"  Sample apps: {len(stats.sample_applications)}")

    # Test conversation engine (if API key available)
    if api_key != 'test-key':
        print("\n🤖 Testing conversation engine...")
        conv_engine = ConversationEngine(config, data_engine, api_key)
        state = ConversationState(
            conversation_id="test",
            config_name=config['name'],
            dataset_stats=stats
        )

        first_q = await conv_engine.generate_next_question(state)
        print(f"✓ Got first question:")
        print(f"  {first_q.get('question', 'N/A')}")
    else:
        print("\n⚠️  Set ANTHROPIC_API_KEY to test conversation engine")

    print("\n✅ All tests passed!")

if __name__ == "__main__":
    asyncio.run(test())
