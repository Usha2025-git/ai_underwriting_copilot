"""
RAG System for AI Underwriting Copilot
Retrieves relevant underwriting policies using vector search
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Try to import ChromaDB, fall back to simple search if not available
try:
    import chromadb
    from chromadb.utils import embedding_functions
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    print("ChromaDB not available, using simple text search")


class RAGSystem:
    """RAG system for querying underwriting policies"""
    
    def __init__(self, policy_dir=None):
        self.policy_dir = policy_dir or os.path.join(
            os.path.dirname(__file__), '..', 'policies'
        )
        self.policies_text = ""
        self.policy_chunks = []
        self.collection = None
        
        # Load policies
        self._load_policies()
        
        # Initialize vector store if ChromaDB available
        if CHROMA_AVAILABLE:
            self._init_vectorstore()
    
    def _load_policies(self):
        """Load all policy documents"""
        for filename in os.listdir(self.policy_dir):
            if filename.endswith('.txt'):
                filepath = os.path.join(self.policy_dir, filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    self.policies_text += content + "\n\n"
        
        # Create chunks for search
        self._create_chunks()
        print(f"Loaded {len(self.policy_chunks)} policy chunks")
    
    def _create_chunks(self):
        """Split policies into searchable chunks"""
        # Split by sections (double newlines or section headers)
        sections = self.policies_text.split('\n\n')
        
        current_chunk = ""
        for section in sections:
            if len(current_chunk) + len(section) < 500:
                current_chunk += section + "\n\n"
            else:
                if current_chunk.strip():
                    self.policy_chunks.append(current_chunk.strip())
                current_chunk = section + "\n\n"
        
        if current_chunk.strip():
            self.policy_chunks.append(current_chunk.strip())
    
    def _init_vectorstore(self):
        """Initialize ChromaDB vector store"""
        try:
            # Use persistent directory
            persist_dir = os.path.join(self.policy_dir, '..', '.chroma')
            
            self.chroma_client = chromadb.PersistentClient(path=persist_dir)
            
            # Use default embedding function
            self.embedding_fn = embedding_functions.DefaultEmbeddingFunction()
            
            # Get or create collection
            self.collection = self.chroma_client.get_or_create_collection(
                name="underwriting_policies",
                embedding_function=self.embedding_fn
            )
            
            # Add chunks if collection is empty
            if self.collection.count() == 0:
                self.collection.add(
                    documents=self.policy_chunks,
                    ids=[f"chunk_{i}" for i in range(len(self.policy_chunks))]
                )
                print(f"Added {len(self.policy_chunks)} chunks to vector store")
            
        except Exception as e:
            print(f"ChromaDB initialization error: {e}")
            self.collection = None
    
    def query_policies(self, question, n_results=3):
        """
        Query policies for relevant information
        
        Args:
            question (str): User question
            n_results (int): Number of results to return
        
        Returns:
            str: Relevant policy context
        """
        if self.collection and CHROMA_AVAILABLE:
            return self._vector_search(question, n_results)
        else:
            return self._simple_search(question, n_results)
    
    def _vector_search(self, question, n_results):
        """Search using ChromaDB embeddings"""
        try:
            results = self.collection.query(
                query_texts=[question],
                n_results=n_results
            )
            
            if results and results['documents']:
                context = "\n\n---\n\n".join(results['documents'][0])
                return context
            
            return self._simple_search(question, n_results)
            
        except Exception as e:
            print(f"Vector search error: {e}")
            return self._simple_search(question, n_results)
    
    def _simple_search(self, question, n_results):
        """Fallback keyword-based search"""
        question_lower = question.lower()
        keywords = question_lower.split()
        
        # Score each chunk by keyword matches
        scored_chunks = []
        for chunk in self.policy_chunks:
            chunk_lower = chunk.lower()
            score = sum(1 for kw in keywords if kw in chunk_lower)
            if score > 0:
                scored_chunks.append((score, chunk))
        
        # Sort by score and return top results
        scored_chunks.sort(reverse=True, key=lambda x: x[0])
        top_chunks = [chunk for _, chunk in scored_chunks[:n_results]]
        
        if top_chunks:
            return "\n\n---\n\n".join(top_chunks)
        
        # Return general policy info if no matches
        return self.policy_chunks[0] if self.policy_chunks else "No policies found."
    
    def get_policy_for_criteria(self, credit_score=None, dti=None, employment=None):
        """
        Get specific policy guidance based on applicant criteria
        
        Args:
            credit_score (int): Applicant's credit score
            dti (float): Debt-to-income ratio
            employment (str): Employment status
        
        Returns:
            dict: Relevant policy guidance
        """
        guidance = {
            "credit_guidance": "",
            "dti_guidance": "",
            "employment_guidance": "",
            "overall_policy": ""
        }
        
        if credit_score:
            query = f"credit score {credit_score} requirements approval"
            guidance["credit_guidance"] = self.query_policies(query, n_results=1)
        
        if dti:
            dti_percent = dti * 100 if dti < 1 else dti
            query = f"debt to income DTI {dti_percent}% ratio limit"
            guidance["dti_guidance"] = self.query_policies(query, n_results=1)
        
        if employment:
            query = f"{employment} employment requirements"
            guidance["employment_guidance"] = self.query_policies(query, n_results=1)
        
        return guidance


# Global instance
_rag_system = None

def get_rag_system():
    """Get or create RAG system instance"""
    global _rag_system
    if _rag_system is None:
        _rag_system = RAGSystem()
    return _rag_system


def query_policies(question, n_results=3):
    """Convenience function to query policies"""
    rag = get_rag_system()
    return rag.query_policies(question, n_results)


# Test the module
if __name__ == "__main__":
    print("=" * 50)
    print("Testing RAG System Module")
    print("=" * 50)
    
    # Initialize RAG system
    rag = RAGSystem()
    
    # Test queries
    test_queries = [
        "What are the credit score requirements?",
        "What is the maximum DTI ratio allowed?",
        "What are the requirements for self-employed applicants?",
        "When should we decline an application?"
    ]
    
    for query in test_queries:
        print(f"\n{'='*50}")
        print(f"Query: {query}")
        print("-" * 50)
        result = rag.query_policies(query, n_results=1)
        print(result[:500] + "..." if len(result) > 500 else result)
    
    print("\n" + "=" * 50)
    print("Test complete!")
    print("=" * 50)
