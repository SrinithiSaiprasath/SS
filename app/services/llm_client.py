"""
LLM Client Service for SeaSense
Handles OpenAI GPT-4o-mini integration and prompt management
"""

import os
import json
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import structlog
from dotenv import load_dotenv

from openai import AsyncOpenAI
from app.utils.prompt_builder import PromptBuilder

# Load environment variables
load_dotenv()

logger = structlog.get_logger()


class LLMClient:
    """OpenAI GPT-4o-mini client for oceanographic data analysis"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        
        self.model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        self.temperature = float(os.getenv("LLM_TEMPERATURE", "0.2"))  # Lower for faster, more focused responses
        self.max_tokens = int(os.getenv("LLM_MAX_TOKENS", "800"))  # Optimized token limit
        
        # Performance optimizations
        self.use_streaming = os.getenv("LLM_USE_STREAMING", "False").lower() == "true"
        self.timeout = int(os.getenv("LLM_TIMEOUT_SECONDS", "30"))  # 30 second timeout
        
        # Initialize OpenAI client with timeout
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            timeout=self.timeout,
            max_retries=2  # Reduce retries for faster failure
        )
        
        # Initialize prompt builder
        self.prompt_builder = PromptBuilder()
        
        # Token usage tracking
        self.total_tokens_used = 0
        self.total_requests = 0
    
    async def analyze_query_and_generate_response(
        self,
        user_query: str,
        retrieved_chunks: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Main method to analyze user query and generate response using GPT-4o-mini
        """
        logger.info("Generating LLM response", query=user_query[:100])
        
        try:
            # Build the prompt
            messages = self.prompt_builder.build_query_prompt(
                user_query=user_query,
                retrieved_chunks=retrieved_chunks,
                context=context or {}
            )
            
            # Call OpenAI API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"}
            )
            
            # Track usage
            self.total_tokens_used += response.usage.total_tokens
            self.total_requests += 1
            
            logger.info(
                "LLM response generated",
                tokens_used=response.usage.total_tokens,
                model=self.model
            )
            
            # Parse response
            response_content = response.choices[0].message.content
            
            try:
                parsed_response = json.loads(response_content)
            except json.JSONDecodeError as e:
                logger.error("Failed to parse LLM response as JSON", 
                           response=response_content[:500], 
                           error=str(e))
                
                # Try to extract answer from incomplete JSON
                answer_text = response_content
                if '"answer":' in response_content:
                    try:
                        # Extract just the answer part from partial JSON
                        start = response_content.find('"answer": "') + len('"answer": "')
                        end = response_content.find('", "', start)
                        if end > start:
                            answer_text = response_content[start:end]
                    except:
                        pass
                
                # Fallback to structured response
                parsed_response = {
                    "answer": answer_text,
                    "visualization_needed": "temperature" in response_content.lower() or "plot" in response_content.lower(),
                    "sources": [],
                    "suggestions": [],
                    "confidence": 0.7
                }
            
            # Add metadata
            parsed_response.update({
                "model_used": self.model,
                "tokens_used": response.usage.total_tokens,
                "timestamp": datetime.utcnow().isoformat(),
                "query": user_query
            })
            
            return parsed_response
            
        except Exception as e:
            logger.error("Failed to generate LLM response", error=str(e))
            raise
    
    async def suggest_visualization(
        self,
        user_query: str,
        data_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate visualization suggestions based on query and available data
        """
        logger.info("Generating visualization suggestions")
        
        try:
            messages = self.prompt_builder.build_visualization_prompt(
                user_query=user_query,
                data_context=data_context
            )
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.2,  # Lower temperature for more consistent suggestions
                max_tokens=300,
                response_format={"type": "json_object"}
            )
            
            self.total_tokens_used += response.usage.total_tokens
            self.total_requests += 1
            
            response_content = response.choices[0].message.content
            parsed_response = json.loads(response_content)
            
            return parsed_response
            
        except Exception as e:
            logger.error("Failed to generate visualization suggestions", error=str(e))
            return {
                "visualization_type": "none",
                "reasoning": "Unable to generate visualization suggestions"
            }
    
    async def explain_data_patterns(
        self,
        data_summary: Dict[str, Any],
        user_focus: Optional[str] = None
    ) -> str:
        """
        Generate explanations for data patterns and scientific insights
        """
        logger.info("Generating data pattern explanations")
        
        try:
            messages = self.prompt_builder.build_explanation_prompt(
                data_summary=data_summary,
                user_focus=user_focus
            )
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.4,
                max_tokens=400
            )
            
            self.total_tokens_used += response.usage.total_tokens
            self.total_requests += 1
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error("Failed to generate data pattern explanation", error=str(e))
            return "Unable to generate explanation for the observed data patterns."
    
    async def classify_query_intent(self, user_query: str) -> Dict[str, Any]:
        """
        Classify the user's query intent to better route the request
        """
        logger.info("Classifying query intent")
        
        try:
            messages = self.prompt_builder.build_intent_classification_prompt(user_query)
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.1,  # Very low temperature for consistent classification
                max_tokens=200,
                response_format={"type": "json_object"}
            )
            
            self.total_tokens_used += response.usage.total_tokens
            self.total_requests += 1
            
            response_content = response.choices[0].message.content
            parsed_response = json.loads(response_content)
            
            return parsed_response
            
        except Exception as e:
            logger.error("Failed to classify query intent", error=str(e))
            return {
                "intent": "general_query",
                "confidence": 0.5,
                "parameters": {}
            }
    
    async def validate_scientific_claim(
        self,
        claim: str,
        supporting_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Validate scientific claims against available oceanographic data
        """
        logger.info("Validating scientific claim")
        
        try:
            messages = self.prompt_builder.build_validation_prompt(
                claim=claim,
                supporting_data=supporting_data
            )
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.2,
                max_tokens=300,
                response_format={"type": "json_object"}
            )
            
            self.total_tokens_used += response.usage.total_tokens
            self.total_requests += 1
            
            response_content = response.choices[0].message.content
            parsed_response = json.loads(response_content)
            
            return parsed_response
            
        except Exception as e:
            logger.error("Failed to validate scientific claim", error=str(e))
            return {
                "validation_status": "error",
                "confidence": 0.0,
                "reasoning": "Unable to validate claim due to processing error"
            }
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get token usage statistics"""
        return {
            "total_tokens_used": self.total_tokens_used,
            "total_requests": self.total_requests,
            "average_tokens_per_request": (
                self.total_tokens_used / self.total_requests 
                if self.total_requests > 0 else 0
            ),
            "model": self.model
        }
    
    def reset_usage_stats(self):
        """Reset token usage statistics"""
        self.total_tokens_used = 0
        self.total_requests = 0
        logger.info("Reset LLM usage statistics")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check if the LLM service is working"""
        try:
            test_messages = [
                {"role": "system", "content": "You are a test assistant."},
                {"role": "user", "content": "Respond with 'OK' if you are working."}
            ]
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=test_messages,
                temperature=0.0,
                max_tokens=10
            )
            
            return {
                "status": "healthy",
                "model": self.model,
                "response": response.choices[0].message.content.strip()
            }
            
        except Exception as e:
            logger.error("LLM health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e)
            }