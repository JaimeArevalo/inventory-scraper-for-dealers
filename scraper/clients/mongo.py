import time
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from pymongo.operations import SearchIndexModel

class MongoDBClient:
    def __init__(self, mongo_uri: str, dealer_name: str, collection_name: str):
        """
        Initializes MongoDB client, selects database and collection.
        """
        self.client = MongoClient(mongo_uri)
        self.db = self.client[dealer_name]
        self.collection = self.db[collection_name]

    def ensure_vector_index(self):
        """
        Creates a vector search index using cosine similarity if it doesn't exist and waits until it is ready.
        """
        try:
            if self.collection.name not in self.collection.database.list_collection_names():
                print(f"⚙️  Collection '{self.collection.name}' does not exist. Creating it...")

                self.collection.insert_one({})
                self.collection.delete_many({})
                print(f"✅ Collection '{self.collection.name}' created.")

            search_index_model = SearchIndexModel(
                definition={
                    "fields": [
                        {
                            "type": "vector",
                            "path": "embedding",
                            "numDimensions": 1536,
                            "similarity": "cosine"
                            # Puedes quitar "quantization" si deseas mayor precisión
                        }
                    ]
                },
                name="vector_index",
                type="vectorSearch"
            )

            existing_indices = self.collection.list_search_indexes()
            for index in existing_indices:
                if index.get("name") == "vector_index":
                    print("✅ The vector index 'vector_index' already exists.")
                    return

            result = self.collection.create_search_index(model=search_index_model)
            print(f"⚙️ Creating new search index called '{result}'.")

            print("⏳ Waiting for the index to be ready. This may take up to a minute...")
            def predicate(idx):
                return idx.get("queryable") is True

            while True:
                indices = list(self.collection.list_search_indexes(result))
                if len(indices) and predicate(indices[0]):
                    break
                time.sleep(5)
            print(f"🚀 The index '{result}' is now ready for queries.")

        except PyMongoError as e:
            print(f"❌ Error creating or verifying the vector index: {e}")

    def insert_vehicles_in_batch(self, vehicles: list[dict]):
        """
        Inserts a batch of vehicle documents into the collection.
        """
        if not vehicles:
            print("ℹ️  No new vehicles to insert.")
            return
        try:
            self.collection.insert_many(vehicles, ordered=False)
            print(f"✅ Inserted {len(vehicles)} new vehicles.")
        except PyMongoError as e:
            print(f"❌ Error inserting vehicles: {e}")

    def get_existing_urls(self):
        """
        Retrieves all existing vehicle URLs from the collection.
        """
        return {doc["url"] for doc in self.collection.find({}, {"url": 1})}

    def delete_removed_vehicles(self, scraped_urls: list[str]):
        """
        Deletes vehicles that no longer appear in the scraped URLs.
        """
        existing_urls = self.get_existing_urls()
        urls_to_remove = list(existing_urls - set(scraped_urls))
        if urls_to_remove:
            result = self.collection.delete_many({"url": {"$in": urls_to_remove}})
            print(f"🗑️ Deleted {result.deleted_count} vehicles no longer on the site.")
        else:
            print("➡️  No vehicles were deleted.")

    def filter_new_urls(self, scraped_urls: list[str]):
        """
        Filters out URLs that are already in the database, returning only new URLs.
        """
        existing_urls = self.get_existing_urls()
        new_urls = [url for url in scraped_urls if url not in existing_urls]
        print(f"🔍 New URLs to process: {len(new_urls)}.")
        return new_urls

    def close(self):
        """
        Closes the MongoDB client connection.
        """
        self.client.close()
