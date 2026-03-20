import pymongo
from clients.gpt import GPTClient
from config import config

gpt_client = GPTClient(api_key=config.openai_api_key)

# connect to your Atlas cluster
client = pymongo.MongoClient(config.mongo_uri)

embebeding = gpt_client.generate_embedding_for_question("Que modelos CADILLAC tienen?")

# define pipeline
pipeline = [
  {
    '$vectorSearch': {
      'index': 'vector_index', 
      'path': 'embedding', 
      'queryVector': embebeding, 
      'numCandidates': 150, 
      'limit': 10
    }
  }, {
    '$project': {
      '_id': 0, 
      'url': 1,
      'year': 1,
      'make': 1,
      'model': 1,
      'exterior_color': 1,
      'interior_color': 1,
      'vin': 1,
      'stock_number': 1,
      'score': {
        '$meta': 'vectorSearchScore'
      }
    }
  }
]

# run pipeline
result = client["merlex_auto_group"]["inventory"].aggregate(pipeline)

# print results
for i in result:
    print(i)
 