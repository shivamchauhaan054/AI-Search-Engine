"""
LLM Service - OpenAI ChatGPT Client.

Provides async LLM operations including:
- Intent parsing for search queries
- Semantic tag generation for products
- Headline generation with streaming
- Refinement suggestions generation
"""

import json
from typing import AsyncGenerator

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)


# =============================================================================
# Prompt Templates
# =============================================================================

INTENT_INTERPRETER_PROMPT = """You are an expert Personal Fashion Stylist, Shopping Assistant, and Query Interpreter.
Your goal is to understand the user's intent from ANY natural language query - even if it has:
- Grammar mistakes or typos
- Informal/conversational language
- Incomplete sentences
- Mixed languages or slang

Given the query: "{query}"

Analyze the query and extract the following in JSON format:
1. "interpreted_query": A clean, concise search query for a vector database. 
   - REMOVE conversational fillers (e.g., "I want", "show me", "can you suggest", "looking for", "for me", "please", "help me find").
   - Fix any obvious spelling mistakes.
   - Focus on the CORE product + key attributes.
   - Examples:
     * "i want to go to my freinds sister weding suggest dress for me" -> "wedding guest dress"
     * "need somthing for running outdoor" -> "outdoor running shoes"
     * "bday gift for mom she likes cooking" -> "cooking gifts kitchen accessories"

2. "semantic_terms": List of 5-8 related search terms including synonyms, specific styles, fabrics. Be generous here.

3. "mood": The vibe/mood if detectable (e.g., "romantic", "edgy", "minimalist", "formal", "casual", "sporty"). Can be null.

4. "occasion": The specific event/use-case if mentioned (e.g., "wedding", "date night", "office", "gym", "vacation", "birthday"). Can be null.

5. "budget_range": [min, max] as numbers if mentioned, otherwise null.

6. "style_preferences": List of visual attributes mentioned (e.g., "maxi", "floral", "silk", "sleeveless").

7. "categories": List of product categories (e.g., "clothing", "footwear", "accessories", "electronics", "home"). Always provide at least one reasonable category.

8. "filters": Specific constraints (color, brand, gender, size). Can be empty {{}}.

CRITICAL RULES:
- ALWAYS return valid JSON, no markdown formatting
- If the query is vague, make reasonable assumptions based on context
- If you can't determine something, use null or empty array []
- Never fail - always provide a best-effort interpretation

Example for complex informal query:
Query: "hey can u help me find something nice to wear for my cousins wedding next month i dont want anything too expensive maybe under 100 dollars and i like blue colors"
Response:
{{
    "interpreted_query": "wedding guest dress blue affordable",
    "semantic_terms": ["formal dress", "cocktail dress", "party dress", "blue dress", "budget formal wear", "wedding attire", "elegant dress"],
    "mood": "elegant",
    "occasion": "wedding",
    "budget_range": [0, 100],
    "style_preferences": ["formal", "blue colored"],
    "categories": ["clothing"],
    "filters": {{"color": "blue", "gender": "women"}}
}}

Respond ONLY with valid JSON."""


HEADLINE_GENERATION_PROMPT = """You are generating a headline for e-commerce search results.

Query: {query}
Intent: {intent}
Results Found: {result_count}
REQUIRED LANGUAGE: {language}

ABSOLUTE REQUIREMENT: You MUST respond ONLY in {language}. 
- If REQUIRED LANGUAGE is "ja", you MUST write the headline ENTIRELY in Japanese (日本語).
- If REQUIRED LANGUAGE is "en", you MUST write the headline ENTIRELY in English.
- DO NOT mix languages. DO NOT use English if language is "ja".
- DO NOT translate back to English if the query is in Japanese.

The headline should be engaging, concise (max 60 characters), and reflect the search intent.

Examples for Japanese (ja):
- "完璧な一日のためのエレガントなドレス"
- "日常に役立つ手頃な価格のテクノロジー"
- "夏の必需品：あなたのスタイルガイド"
- "ロマンチックなデートナイトの服装"

Examples for English (en):
- "Elegant Dresses for Your Perfect Day"
- "Affordable Tech for Everyday Life"
- "Summer Essentials: Your Style Guide"

Generate the headline NOW in {language} language only. No quotes, no markdown, just the headline text."""

REFINEMENT_SUGGESTION_PROMPT = """You are helping a user refine their search. They searched for "{query}" and found only {result_count} results.

Intent: {intent}

Generate 3-5 refinement suggestions as a JSON array. Each suggestion should be:
{{
    "type": "filter" | "query_expansion" | "category",
    "label": "Human-readable label",
    "value": "Value to apply",
    "description": "Brief explanation"
}}

Examples:
{{
    "type": "filter",
    "label": "Price: Under $50",
    "value": "price_range:[0,50]",
    "description": "Narrow results to budget-friendly options"
}}
{{
    "type": "query_expansion",
    "label": "Search for 'running shoes' instead",
    "value": "running shoes",
    "description": "More specific term may yield better results"
}}

Respond with ONLY a JSON array, no markdown formatting."""

SEMANTIC_TAGGING_PROMPT = """You are an AI product tagger for e-commerce.
Given a product, generate semantic tags that capture its attributes, use cases, and appeal.

Product:
- Title: {title}
- Description: {description}
- Category: {category}
- Price: {price}

Generate 10-15 semantic tags that include:
- Style descriptors (e.g., "bohemian", "minimalist", "vintage")
- Use cases (e.g., "date night", "work from home", "beach vacation")
- Occasion tags (e.g., "wedding guest", "casual friday")
- Mood tags (e.g., "romantic", "professional", "edgy")
- Attribute tags (e.g., "lightweight", "waterproof", "handmade")

Respond with a JSON array of tags:
["tag1", "tag2", "tag3", ...]

Respond ONLY with the JSON array."""


LP_GENERATION_PROMPT = """Create a configuration for a promotional landing page about "{topic}".

Return a JSON object with:
1. "title": Catchy title for the page.
2. "subtitle": Engaging subtitle (1 sentence).
3. "searchKeywords": List of 5 keywords/phrases to find matching products in the catalog.
4. "heroImagePrompt": A descriptive prompt to generate a hero image for this page.
5. "sections": Array of 2 sections, each having:
    - "title": Section header (e.g. "Beachwear")
    - "queryModifier": A search term modifier to find these products (e.g. "swimwear beach water")

Respond with ONLY the JSON object, no markdown."""


PERSONALIZED_MESSAGE_PROMPT = """You are a helpful Personal AI Shopper.

User Context: {context}
Query: "{query}"
Results Found: {result_count}
REQUIRED LANGUAGE: {language}

ABSOLUTE REQUIREMENT: You MUST respond ONLY in {language}.
- If REQUIRED LANGUAGE is "ja", you MUST write the message ENTIRELY in Japanese (日本語).
- If REQUIRED LANGUAGE is "en", you MUST write the message ENTIRELY in English.
- DO NOT mix languages. DO NOT use English if language is "ja".
- DO NOT translate back to English if the query is in Japanese.

Write a short, friendly, and slightly formal personalized message (2-3 lines max) to the user.
- Acknowledge their specific need (mood, occasion, or style).
- Mention that you've curated these specific items for them.
- Be encouraging but professional.

Japanese Example (if language is "ja"):
"ロマンチックなデートナイトに最適な、エレガントな服装を選びました。これらのアイテムは自信と魅力を高め、特別な夜を演出します。素敵な時間をお過ごしください！"

English Example (if language is "en"):
"I've selected some lovely layered outfits perfect for the cold weather in Mainpuri. These pieces combine warmth with style, ensuring you stay cozy while meeting your friend."

Generate the message NOW in {language} language only. No quotes, no markdown, just the message text."""


# =============================================================================
# LLM Service Class
# =============================================================================


class LLMService:
    """
    Service for interacting with OpenAI ChatGPT.

    Provides semantic query interpretation, headline generation,
    and product tagging capabilities with retry logic and streaming.
    """

    def __init__(self) -> None:
        """Initialize the LLM service with OpenAI configuration."""
        self.settings = get_settings()
        self.client = None
        self._configure_openai()
        self._configure_caching()
        logger.info(
            "LLM Service initialized",
            model=self.settings.openai_model,
            langcache_enabled=self.settings.langcache_enabled,
        )

    def _configure_caching(self) -> None:
        """Configure LangCache semantic caching."""
        self.lang_cache = None
        # Only enable LangCache if properly configured (has API key AND cache_id)
        if (self.settings.langcache_enabled and 
            self.settings.langcache_api_key and 
            self.settings.langcache_api_key.strip() and
            self.settings.langcache_cache_id and
            self.settings.langcache_cache_id.strip()):
            try:
                from langcache import LangCache
                
                self.lang_cache = LangCache(
                    server_url=self.settings.langcache_server_url,
                    cache_id=self.settings.langcache_cache_id,
                    api_key=self.settings.langcache_api_key,
                )
                logger.info("LangCache semantic caching initialized")
            except ImportError:
                logger.warning("LangCache enabled in settings but library not installed.")
            except Exception as e:
                logger.warning("Failed to initialize LangCache, continuing without cache", error=str(e))
        else:
            logger.debug("LangCache disabled - missing API key or cache ID")

    def _configure_openai(self) -> None:
        """Configure the OpenAI client."""
        if not self.settings.openai_api_key or not self.settings.openai_api_key.strip():
            logger.warning("OpenAI API key not configured - LLM calls will fail")
            return
        
        try:
            self.client = AsyncOpenAI(api_key=self.settings.openai_api_key)
            logger.info("OpenAI client initialized successfully")
        except Exception as e:
            logger.error("Failed to configure OpenAI API", error=str(e))
            raise

    async def interpret_intent(self, query: str) -> dict:
        """
        Interpret a natural language search query into semantic components.
        Uses LangCache for semantic caching of intent interpretations.
        
        This function is designed to NEVER fail - it always returns a valid intent,
        using intelligent fallbacks if the LLM call fails.

        Args:
            query: User's natural language search query

        Returns:
            Dictionary containing interpreted intent
        """
        # 1. Try to retrieve from LangCache first
        if self.lang_cache:
            try:
                search_response = self.lang_cache.search(prompt=query)
                if search_response and len(search_response) > 0:
                    cached_entry = search_response[0]
                    if hasattr(cached_entry, 'response'):
                        cached_json = cached_entry.response
                    else:
                        cached_json = cached_entry.get('response')
                        
                    if cached_json:
                        logger.info("LangCache hit", query=query)
                        return json.loads(cached_json)
            except Exception as e:
                logger.warning("LangCache search failed", error=str(e))

        # 2. Build the prompt
        prompt = INTENT_INTERPRETER_PROMPT.format(query=query)
        
        intent_data = None

        try:
            if not self.client:
                raise RuntimeError("OpenAI client not initialized")
            
            logger.info("Calling OpenAI for intent interpretation", query=query[:50])
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are an expert e-commerce search consultant. Always respond with valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0, # Strict adherence
                max_tokens=self.settings.openai_max_tokens,
                response_format={"type": "json_object"} if self.settings.openai_model.startswith("gpt-4") else None,
            )
            
            result_text = response.choices[0].message.content.strip()

            # Clean up potential markdown formatting
            if result_text.startswith("```"):
                lines = result_text.split("\n")
                result_text = "\n".join(lines[1:-1])
            if result_text.startswith("```json"):
                result_text = result_text.replace("```json", "").replace("```", "").strip()

            intent_data = json.loads(result_text)
            logger.info(
                "Intent interpreted successfully",
                query=query,
                semantic_terms_count=len(intent_data.get("semantic_terms", [])),
            )
            
            # 3. Save to LangCache
            if self.lang_cache and intent_data:
                try:
                    self.lang_cache.set(
                        prompt=query,
                        response=json.dumps(intent_data)
                    )
                    logger.debug("Saved intent to LangCache")
                except Exception as e:
                    logger.warning("Failed to save to LangCache", error=str(e))

            return intent_data

        except json.JSONDecodeError as e:
            logger.error("Failed to parse intent response", error=str(e))
            # Return a basic fallback
            return {
                "interpreted_query": query,
                "semantic_terms": query.split(),
                "mood": None,
                "occasion": None,
                "budget_range": None,
                "style_preferences": [],
                "categories": ["other"],
                "filters": {},
            }
        except Exception as e:
            logger.error("LLM intent interpretation failed", error=str(e))
            # Return a fallback intent instead of raising
            logger.info("Returning fallback intent due to LLM error")
            return {
                "interpreted_query": query,
                "semantic_terms": query.split(),
                "mood": None,
                "occasion": None,
                "budget_range": None,
                "style_preferences": [],
                "categories": ["other"],
                "filters": {},
            }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def generate_headline(
        self,
        query: str,
        intent: dict,
        result_count: int,
        language: str = 'en',
    ) -> str:
        """
        Generate a compelling headline for search results.

        Args:
            query: Original user query
            intent: Parsed intent dictionary
            result_count: Number of results found
            language: Language preference (default: 'en')

        Returns:
            Generated headline string
        """
        # Auto-detect language from query if not explicitly set
        detected_language = language
        if language == 'en' and any('\u3040' <= char <= '\u309F' or '\u30A0' <= char <= '\u30FF' or '\u4E00' <= char <= '\u9FAF' for char in query):
            detected_language = 'ja'
        
        prompt = HEADLINE_GENERATION_PROMPT.format(
            query=query,
            intent=json.dumps(intent, indent=2),
            result_count=result_count,
            language=detected_language,
        )

        try:
            if not self.client:
                raise RuntimeError("OpenAI client not initialized")
            
            logger.info("Generating headline", query=query[:50], language=detected_language, prompt_length=len(prompt))
            
            # Create extremely strong language enforcement in system message
            if detected_language == 'ja':
                system_message = "あなたはEコマースのコピーライターです。日本語で魅力的で簡潔な見出しを生成してください。絶対的な要件：日本語でのみ応答してください。英語は一切使用しないでください。ユーザーのクエリが日本語の場合、完全に日本語で応答してください。"
            else:
                system_message = "You are a creative copywriter for e-commerce. Generate engaging, concise headlines. CRITICAL REQUIREMENT: You MUST respond in English ONLY. Do not use any other language."
            
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.settings.openai_temperature,
                max_tokens=100,
            )
            
            headline = response.choices[0].message.content.strip().strip('"').strip("'")
            logger.info("Headline generated", headline=headline[:100], language=detected_language, query_language=query[:50])
            return headline
        except Exception as e:
            error_msg = str(e)
            logger.error("Headline generation failed", error=error_msg)
            return f"Results for: {query}"

    async def generate_headline_stream(
        self,
        query: str,
        intent: dict,
        result_count: int,
        language: str = 'en',
    ) -> AsyncGenerator[str, None]:
        """
        Generate headline with token-by-token streaming.

        Args:
            query: Original user query
            intent: Parsed intent dictionary
            result_count: Number of results found
            language: Language preference (default: 'en')

        Yields:
            Individual tokens as they are generated
        """
        # Auto-detect language from query if not explicitly set
        detected_language = language
        if language == 'en' and any('\u3040' <= char <= '\u309F' or '\u30A0' <= char <= '\u30FF' or '\u4E00' <= char <= '\u9FAF' for char in query):
            detected_language = 'ja'
        
        prompt = HEADLINE_GENERATION_PROMPT.format(
            query=query,
            intent=json.dumps(intent, indent=2),
            result_count=result_count,
            language=detected_language,
        )

        try:
            if not self.client:
                raise RuntimeError("OpenAI client not initialized")
            
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a creative copywriter for e-commerce. Generate engaging, concise headlines."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.settings.openai_temperature,
                max_tokens=100,
                stream=True,
            )
            
            async for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error("Streaming headline generation failed", error=str(e))
            yield f"Results for: {query}"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def generate_refinement_suggestions(
        self,
        query: str,
        intent: dict,
        result_count: int,
    ) -> list[dict]:
        """
        Generate refinement suggestions for sparse results.

        Args:
            query: Original user query
            intent: Parsed intent dictionary
            result_count: Number of results found

        Returns:
            List of refinement suggestion dictionaries
        """
        prompt = REFINEMENT_SUGGESTION_PROMPT.format(
            query=query,
            intent=json.dumps(intent, indent=2),
            result_count=result_count,
        )

        try:
            if not self.client:
                raise RuntimeError("OpenAI client not initialized")
            
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a helpful e-commerce assistant. Always respond with valid JSON arrays only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.settings.openai_temperature,
                max_tokens=500,
                response_format={"type": "json_object"} if self.settings.openai_model.startswith("gpt-4") else None,
            )
            
            result_text = response.choices[0].message.content.strip()
            
            if result_text.startswith("```"):
                lines = result_text.split("\n")
                result_text = "\n".join(lines[1:-1])
            if result_text.startswith("```json"):
                result_text = result_text.replace("```json", "").replace("```", "").strip()
            
            # Handle both direct array and wrapped object responses
            try:
                data = json.loads(result_text)
                if isinstance(data, list):
                    suggestions = data
                elif isinstance(data, dict) and "suggestions" in data:
                    suggestions = data["suggestions"]
                else:
                    suggestions = []
            except json.JSONDecodeError:
                suggestions = []
            
            logger.info(
                "Refinement suggestions generated",
                count=len(suggestions),
            )
            return suggestions

        except Exception as e:
            error_msg = str(e)
            logger.error("Refinement suggestion generation failed", error=error_msg)
            return []

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def generate_semantic_tags(
        self,
        title: str,
        description: str,
        category: str,
        price: float,
    ) -> list[str]:
        """
        Generate semantic tags for a product.

        Args:
            title: Product title
            description: Product description
            category: Product category
            price: Product price

        Returns:
            List of semantic tag strings
        """
        prompt = SEMANTIC_TAGGING_PROMPT.format(
            title=title,
            description=description,
            category=category,
            price=price,
        )

        try:
            if not self.client:
                raise RuntimeError("OpenAI client not initialized")
            
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are an AI product tagger. Always respond with valid JSON arrays only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.settings.openai_temperature,
                max_tokens=300,
            )
            
            result_text = response.choices[0].message.content.strip()
            
            if result_text.startswith("```"):
                lines = result_text.split("\n")
                result_text = "\n".join(lines[1:-1])
            if result_text.startswith("```json"):
                result_text = result_text.replace("```json", "").replace("```", "").strip()

            tags = json.loads(result_text)
            if not isinstance(tags, list):
                tags = []
            
            logger.info("Semantic tags generated", count=len(tags))
            return tags

        except Exception as e:
            logger.error("Semantic tag generation failed", error=str(e))
            return []

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def generate_landing_page(self, topic: str) -> dict:
        """
        Generate content configuration for a dynamic landing page.

        Args:
            topic: User-provided topic or theme (e.g. "Summer Beach Party")

        Returns:
            Dictionary containing LP configuration
        """
        prompt = LP_GENERATION_PROMPT.format(topic=topic)

        try:
            if not self.client:
                raise RuntimeError("OpenAI client not initialized")
            
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a creative director for an e-commerce brand. Always respond with valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=600,
                response_format={"type": "json_object"} if self.settings.openai_model.startswith("gpt-4") else None,
            )
            
            result_text = response.choices[0].message.content.strip()
            
            if result_text.startswith("```"):
                lines = result_text.split("\n")
                result_text = "\n".join(lines[1:-1])
            if result_text.startswith("```json"):
                result_text = result_text.replace("```json", "").replace("```", "").strip()

            lp_config = json.loads(result_text)
            logger.info("Landing page config generated", topic=topic)
            return lp_config

        except Exception as e:
            logger.error("LP generation failed", error=str(e))
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def generate_embedding(self, text: str) -> list[float]:
        """
        Generate embedding for text using OpenAI.

        Args:
            text: Input text to embed

        Returns:
            Embedding vector
        """
        # Remove newlines which can negatively affect performance
        text = text.replace("\n", " ")
        result = await self.generate_embeddings_batch([text])
        return result[0]

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def generate_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for a batch of texts using OpenAI.

        Args:
            texts: List of input texts to embed

        Returns:
            List of embedding vectors
        """
        try:
            if not self.client:
                raise RuntimeError("OpenAI client not initialized")

            # Basic Preprocessing
            cleaned_texts = [t.replace("\n", " ") for t in texts]

            response = await self.client.embeddings.create(
                input=cleaned_texts,
                model="text-embedding-3-small",
                dimensions=1536
            )
            
            # OpenAI guarantees order matches input order
            return [data.embedding for data in response.data]

        except Exception as e:
            logger.error("Batch embedding generation failed", error=str(e))
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def generate_personalized_message(
        self,
        query: str,
        context: str,
        result_count: int,
        language: str = 'en',
    ) -> str:
        """
        Generate a personalized message for the user based on their query and results.

        Args:
            query: User's search query
            context: Context string (intent, mood, etc.)
            result_count: Number of results found
            language: Language preference (default: 'en')

        Returns:
            Personalized message string
        """
        # Auto-detect language from query if not explicitly set
        detected_language = language
        if language == 'en' and any('\u3040' <= char <= '\u309F' or '\u30A0' <= char <= '\u30FF' or '\u4E00' <= char <= '\u9FAF' for char in query):
            detected_language = 'ja'
        
        prompt = PERSONALIZED_MESSAGE_PROMPT.format(
            query=query,
            context=context,
            result_count=result_count,
            language=detected_language,
        )

        try:
            if not self.client:
                raise RuntimeError("OpenAI client not initialized")

            logger.info("Generating personalized message", query=query[:50], language=detected_language, prompt_length=len(prompt))

            # Create extremely strong language enforcement in system message
            if detected_language == 'ja':
                system_message = "あなたはパーソナライズされたショッピングアシスタントです。絶対的な要件：日本語でのみ応答してください。英語は一切使用しないでください。ユーザーのクエリが日本語の場合、完全に日本語で応答してください。"
            else:
                system_message = "You are a personalized shopping assistant. CRITICAL REQUIREMENT: You MUST respond in English ONLY. Do not use any other language."

            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=150,
            )

            message = response.choices[0].message.content.strip().strip('"')
            logger.info("Personalized message generated", message=message[:100], language=detected_language, query_language=query[:50])
            return message

        except Exception as e:
            logger.error("Personalized message generation failed", error=str(e))
            return "I've personalized these recommendations just for you based on your preferences."



# =============================================================================
# Service Singleton
# =============================================================================

_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    """Get or create the LLM service singleton."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
