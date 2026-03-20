import tiktoken
from openai import OpenAI

class GPTClient:
    def __init__(self, api_key: str):
        """
        Initializes the OpenAI client with the provided API key.
        """
        self.client = OpenAI(api_key=api_key)

    def count_tokens(self, text: str):
        """
        Counts the number of tokens in the given text using the model encoding.
        """
        encoding = tiktoken.encoding_for_model("text-embedding-ada-002")
        return len(encoding.encode(text))

    def generate_embeddings_for_texts(self, texts: list[str], max_tokens: int = 8000):
        """
        Generates embeddings for a list of texts in batches respecting max_tokens limit.
        """
        batches = []
        batch = []
        batch_token_count = 0

        for text in texts:
            tokens = self.count_tokens(text)
            if batch_token_count + tokens > max_tokens:
                batches.append(batch)
                batch = []
                batch_token_count = 0
            batch.append(text)
            batch_token_count += tokens
        if batch:
            batches.append(batch)

        all_embeddings = []
        for i, batch_texts in enumerate(batches, 1):
            print(f"🧠 Processing batch {i}/{len(batches)} with {len(batch_texts)} texts")
            response = self.client.embeddings.create(input=batch_texts, model="text-embedding-ada-002")
            batch_embeddings = [e.embedding for e in response.data]
            all_embeddings.extend(batch_embeddings)

        return all_embeddings

    def build_embedding_text(self, car: dict):
        """
        Constructs a single text string from car details for embedding generation.
        """
        fields = ["year", "make", "model", "exterior_color", "interior_color", "vin", "stock_number"]
        return " ".join(str(car.get(field) or "") for field in fields).strip()

    def generate_embedding_for_question(self, question: str):
        """
        Generates a single embedding for the provided question text.
        """
        if not question.strip():
            raise ValueError("Question must not be empty.")
        
        print(f"🧠 Generating embedding for question: '{question}'")
        response = self.client.embeddings.create(
            input=[question],
            model="text-embedding-ada-002"
        )
        return response.data[0].embedding