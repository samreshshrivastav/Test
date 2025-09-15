#!/usr/bin/env python3
"""
Script to reseed the quiz questions with the expanded question set
"""

import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

async def reseed_questions():
    # Connect to MongoDB
    mongo_url = os.environ['MONGO_URL']
    client = AsyncIOMotorClient(mongo_url)
    db = client[os.environ['DB_NAME']]
    
    print("🗑️  Clearing existing questions...")
    result = await db.quiz_questions.delete_many({})
    print(f"   Deleted {result.deleted_count} existing questions")
    
    print("🌱 Reseeding with expanded question set...")
    
    # Import and run the seed function from server
    import sys
    sys.path.append('/app/backend')
    from server import seed_quiz_questions
    
    await seed_quiz_questions()
    
    # Verify the count
    count = await db.quiz_questions.count_documents({})
    print(f"✅ Successfully seeded {count} questions")
    
    # Show breakdown by category
    pipeline = [
        {"$group": {"_id": "$tree_category", "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]
    
    categories = await db.quiz_questions.aggregate(pipeline).to_list(length=None)
    print("\n📊 Questions by category:")
    for category in categories:
        print(f"   {category['_id']}: {category['count']} questions")
    
    client.close()
    print("\n🎉 Question reseeding complete!")

if __name__ == "__main__":
    asyncio.run(reseed_questions())