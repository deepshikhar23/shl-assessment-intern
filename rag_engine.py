import json
import os
import chromadb
import google.generativeai as genai 
from dotenv import load_dotenv

load_dotenv()

# We use type: ignore to stop VS Code from flagging valid library code
genai.configure(api_key=os.getenv("GOOGLE_API_KEY")) # type: ignore

class AssessmentRAG:
    def __init__(self, data_file="shl_assessments.json", db_path="./chroma_db"):
        self.chroma_client = chromadb.PersistentClient(path=db_path)
        self.collection = self.chroma_client.get_or_create_collection(name="shl_assessments")
        self.model = genai.GenerativeModel('gemini-pro') # type: ignore
        self.data_file = data_file
        
        # Load data if collection is empty
        if self.collection.count() == 0:
            self._ingest_data()

    def _get_embedding(self, text):
        try:
            result = genai.embed_content( # type: ignore
                model="models/embedding-001",
                content=text,
                task_type="retrieval_document",
                title="Assessment Embedding"
            )
            return result['embedding']
        except:
            return [0.0] * 768 # Fallback empty vector if API fails momentarily

    def _ingest_data(self):
        print("Ingesting data into database...")
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except FileNotFoundError:
            print(f"File {self.data_file} not found. Run ingest_data.py first!")
            return

        ids = []
        documents = []
        metadatas = []
        embeddings = []
        
        for i, item in enumerate(data):
            # Create text string for AI to read
            text_to_embed = f"{item['name']} - {item['description']} - {', '.join(item['test_type'])}"
            
            ids.append(str(i))
            documents.append(text_to_embed)
            
            # Simple metadata storage with explicit string conversion
            meta = {
                "name": str(item.get("name", "")),
                "url": str(item.get("url", "")),
                "adaptive_support": str(item.get("adaptive_support", "No")),
                "description": str(item.get("description", "")),
                "duration": int(item.get("duration", 0)),
                "remote_support": str(item.get("remote_support", "Yes")),
                "test_type_str": ",".join(item.get("test_type", []))
            }
            metadatas.append(meta)
            
            try:
                embeddings.append(self._get_embedding(text_to_embed))
            except:
                continue

            # Batch add every 50 to avoid memory issues
            if len(ids) >= 50:
                self.collection.add(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)
                ids, documents, metadatas, embeddings = [], [], [], []
                print(f"Processed {i} items...")

        # Add remaining
        if ids:
            self.collection.add(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)
        
        print("Ingestion Done.")

    def recommend(self, query, top_k=10):
        # Get embedding for user query
        query_emb = self._get_embedding(query)
        
        # Simple Search
        results = self.collection.query(
            query_embeddings=[query_emb],
            n_results=top_k
        )
        
        final_results = []
        if results['metadatas']:
            for r in results['metadatas'][0]:
                # Format exactly as required
                type_str = str(r.get('test_type_str', ""))
                final_results.append({
                    "url": r.get('url'),
                    "name": r.get('name'),
                    "adaptive_support": r.get('adaptive_support'),
                    "description": r.get('description'),
                    "duration": int(r.get('duration')),
                    "remote_support": r.get('remote_support'),
                    "test_type": type_str.split(",") if type_str else []
                })
        
        return final_results

rag_engine = None
def get_engine():
    global rag_engine
    if rag_engine is None:
        rag_engine = AssessmentRAG()
    return rag_engine