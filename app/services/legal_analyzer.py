import json
import re
from app.services.gemini_service import GeminiService


class LegalAnalyzer:
    """Service for analyzing legal documents using AI"""
    
    def __init__(self):
        self.gemini = GeminiService()
        self.clause_categories = {
            'parties_definitions': 'Parties & Definitions',
            'payment': 'Payment Terms',
            'term_termination': 'Term & Termination',
            'liability': 'Liability & Indemnification',
            'confidentiality': 'Confidentiality',
            'ip': 'Intellectual Property',
            'dispute_resolution': 'Dispute Resolution',
            'general': 'General Provisions'
        }
    
    def identify_clauses(self, document_input, document_type=None):
        """
        Identify and extract clauses from document
        
        Args:
            document_input: Full document text (str) or Gemini file object
            document_type: Type of document (optional)
        
        Returns:
            List of clause dictionaries
        """
        system_instruction = """You are an expert legal document analyzer. Your task is to identify and extract individual clauses from legal documents.

CRITICAL: You must extract EVERY single clause found in the document. Do not skip any. Do not summarize multiple clauses into one unless they are sub-clauses of the same section.

For each clause, identify:
1. Clause number (if present, e.g., "3.2", "8.1")
2. Clause title/heading (generate a descriptive title if none exists)
3. Category (parties_definitions, payment, term_termination, liability, confidentiality, ip, dispute_resolution, or general)
4. Original clause text
5. Page reference if indicated
6. Section reference if indicated

Be thorough and identify ALL clauses, not just major ones. Do not truncate the list."""

        base_prompt = """Analyze this legal document and extract ALL clauses.

Return a JSON array of clauses with this structure:
[
  {{
    "clause_number": "1.1",
    "title": "Parties to Agreement",
    "category": "parties_definitions",
    "original_text": "full clause text here",
    "page_reference": "Page 1"
  }}
]

Categories must be one of: parties_definitions, payment, term_termination, liability, confidentiality, ip, dispute_resolution, general"""

        if hasattr(document_input, 'name') or hasattr(document_input, 'uri'):
            # It's a Gemini file object
            prompt = [document_input, base_prompt]
        else:
            prompt = f"{base_prompt}\n\nDocument text:\n{document_input}"

        result = self.gemini.generate_structured_content(prompt, system_instruction, temperature=0.3)
        
        if result and isinstance(result, list):
            # Validate and clean results
            for clause in result:
                if not clause.get('title'):
                    clause['title'] = 'Untitled Clause'
            return result
        elif result and isinstance(result, dict) and 'clauses' in result:
            clauses = result['clauses']
            for clause in clauses:
                if not clause.get('title'):
                    clause['title'] = 'Untitled Clause'
            return clauses
        
        # Fallback: basic clause extraction
        if isinstance(document_input, str):
            return self._fallback_clause_extraction(document_input)
        
        return []
    
    def _fallback_clause_extraction(self, text):
        """Fallback method if AI extraction fails"""
        clauses = []
        
        # Simple pattern matching for numbered clauses
        patterns = [
            r'(\d+[\.\d]*)\s+([A-Z][^\n]{10,100})\n([^\n]+(?:\n(?!\d+[\.\d]*\s+[A-Z])[^\n]+)*)',
        ]
        
        for i, pattern in enumerate(patterns):
            matches = re.finditer(pattern, text, re.MULTILINE)
            for match in matches:
                clauses.append({
                    'clause_number': match.group(1),
                    'title': match.group(2).strip(),
                    'category': 'general',
                    'original_text': match.group(3).strip()[:1000],
                    'page_reference': 'Unknown'
                })
        
        return clauses  # Return all found clauses in fallback
    
    def assess_risk(self, clause_text, clause_category, document_type=None):
        """
        Assess risk level of a clause
        
        Args:
            clause_text: The clause text
            clause_category: Category of the clause
            document_type: Type of document
        
        Returns:
            dict with risk_level, risk_score, risk_explanation, recommendations, standard_comparison
        """
        system_instruction = """You are an expert legal analyst specializing in contract risk assessment. Evaluate clauses for potential risks to one or both parties.

Risk levels:
- low: Standard, balanced, minimal risk
- medium: Some concerns, may need attention
- high: Significant concerns, should negotiate
- critical: Severe imbalance, strongly recommend changes

Provide structured risk assessment with explanations and recommendations."""

        prompt = f"""Assess the risk level of this legal clause:

Category: {clause_category}
Clause text: {clause_text}

Provide a JSON response with:
{{
  "risk_level": "low|medium|high|critical",
  "risk_score": 1-10,
  "risk_explanation": "detailed explanation of risks",
  "recommendations": ["recommendation 1", "recommendation 2"],
  "standard_comparison": "how this compares to industry standards"
}}"""

        result = self.gemini.generate_structured_content(prompt, system_instruction, temperature=0.4)
        
        if result and isinstance(result, dict):
            return {
                'risk_level': result.get('risk_level', 'low'),
                'risk_score': result.get('risk_score', 3),
                'risk_explanation': result.get('risk_explanation', ''),
                'recommendations': result.get('recommendations', []),
                'standard_comparison': result.get('standard_comparison', '')
            }
        
        # Fallback
        return {
            'risk_level': 'low',
            'risk_score': 3,
            'risk_explanation': 'Unable to assess risk automatically.',
            'recommendations': [],
            'standard_comparison': ''
        }
    
    def analyze_clause_details(self, clause_text, clause_category, document_type=None):
        """
        Analyze clause details: Risk assessment and Plain English translation in one call.
        """
        system_instruction = """You are an expert legal simplifier. Your goal is to explain legal clauses in the shortest, simplest way possible (EL15).
        
        GUIDELINES:
        1. "plain_english_explanation": Explain EXACTLY what the clause does in 1-2 short, simple sentences. No fluff. Use 8th-grade reading level. Focus on the core obligation or right.
        2. "why_it_matters": One short sentence on the practical impact to the user.
        3. "risk_explanation": Brief and direct explanation of risks (if any).
        4. Assess risk level accurately.
        """
        
        prompt = f"""Analyze this legal clause:
        
        Category: {clause_category}
        Clause: {clause_text}
        
        Return JSON:
        {{
            "risk_level": "low|medium|high|critical",
            "risk_score": 1-10,
            "risk_explanation": "Brief explanation of risks",
            "plain_english_explanation": "Concise, simple summary (max 2 sentences)",
            "why_it_matters": "One sentence on importance",
            "recommendations": ["Brief recommendation"],
            "standard_comparison": "Brief comparison"
        }}
        """
        
        result = self.gemini.generate_structured_content(prompt, system_instruction, temperature=0.4)
        
        if result and isinstance(result, dict):
            return result
            
        # Fallback
        return {
            'risk_level': 'low',
            'risk_score': 3,
            'risk_explanation': 'Standard clause.',
            'plain_english_explanation': 'This clause outlines specific terms of the agreement.',
            'why_it_matters': 'It is important to understand your obligations.',
            'recommendations': [],
            'standard_comparison': ''
        }

    def translate_to_plain_english(self, clause_text, clause_category, context=None):
        """
        Translate legal clause to plain English
        
        Args:
            clause_text: The clause text
            clause_category: Category of the clause
            context: Additional context
        
        Returns:
            dict with plain_english_explanation and why_it_matters
        """
        system_instruction = """You are an expert at translating complex legal language into simple, clear English that anyone can understand. Avoid jargon and explain concepts simply."""

        prompt = f"""Translate this legal clause into plain English:

Clause: {clause_text}

Provide JSON response:
{{
  "plain_english_explanation": "Simple explanation of what this clause means",
  "why_it_matters": "Why this clause is important and what impact it has"
}}

Keep explanations concise (2-4 sentences each)."""

        result = self.gemini.generate_structured_content(prompt, system_instruction, temperature=0.5)
        
        if result and isinstance(result, dict):
            return {
                'plain_english_explanation': result.get('plain_english_explanation', ''),
                'why_it_matters': result.get('why_it_matters', '')
            }
        
        # Fallback
        return {
            'plain_english_explanation': 'This clause defines specific terms and conditions in the agreement.',
            'why_it_matters': 'Understanding this clause helps you know your rights and obligations.'
        }
    
    def extract_document_context(self, document_input):
        """
        Extract key metadata from document
        
        Args:
            document_input: Full document text or Gemini file object
        
        Returns:
            dict with parties, dates, amounts, terms
        """
        system_instruction = """Extract key information from legal documents: parties involved, important dates, financial amounts, and key terms."""

        base_prompt = """Extract key information from this legal document.

If the document is an image or scanned PDF, use OCR to read it.

Return JSON:
{{
  "party_a_name": "Name of first party",
  "party_a_role": "Role (e.g., Service Provider)",
  "party_b_name": "Name of second party",
  "party_b_role": "Role (e.g., Client)",
  "effective_date": "YYYY-MM-DD or null",
  "expiration_date": "YYYY-MM-DD or null",
  "contract_value": 50000.00 or null,
  "contract_currency": "USD" or null,
  "governing_law": "Jurisdiction",
  "key_dates": ["list of important dates"],
  "key_terms": {{"term1": "value1"}}
}}"""

        if hasattr(document_input, 'name') or hasattr(document_input, 'uri'):
            prompt = [document_input, base_prompt]
        else:
            prompt = f"{base_prompt}\n\nDocument text:\n{document_input[:15000]}"

        result = self.gemini.generate_structured_content(prompt, system_instruction, temperature=0.3)
        
        if result and isinstance(result, dict):
            return result
        
        return {}
    
    def generate_executive_summary(self, document_input, document_type=None):
        """
        Generate an executive summary of the document
        """
        system_instruction = """You are a senior legal analyst. Create a concise executive summary of this legal document.
        Focus on the core purpose, key obligations, and main risks.
        Keep it to 2-3 paragraphs. Use plain English."""

        base_prompt = f"""Summarize this {document_type or 'legal document'}.

Return a JSON response:
{{
  "summary": "The executive summary text...",
  "key_points": ["Key point 1", "Key point 2", "Key point 3"]
}}"""

        if hasattr(document_input, 'name') or hasattr(document_input, 'uri'):
            prompt = [document_input, base_prompt]
        else:
            prompt = f"{base_prompt}\n\nDocument text:\n{document_input[:15000]}"

        result = self.gemini.generate_structured_content(prompt, system_instruction, temperature=0.4)
        
        if result and isinstance(result, dict):
            return result
        return {"summary": "Summary generation failed.", "key_points": []}

    def identify_missing_clauses(self, found_clauses, document_type=None):
        """
        Identify recommended clauses that are missing
        
        Args:
            found_clauses: List of clauses found in document
            document_type: Type of document
        
        Returns:
            List of missing clause dictionaries
        """
        found_categories = [c.get('category', '') for c in found_clauses]
        
        # Standard recommended clauses
        standard_clauses = {
            'force_majeure': {
                'name': 'Force Majeure',
                'importance': 'recommended',
                'why_important': 'Protects both parties from liability when unable to fulfill contract due to extraordinary events beyond their control.',
                'categories': ['general']
            },
            'data_protection': {
                'name': 'Data Protection',
                'importance': 'important',
                'why_important': 'Defines how personal data will be handled, stored, and protected.',
                'categories': ['confidentiality']
            },
            'amendment': {
                'name': 'Amendment Process',
                'importance': 'recommended',
                'why_important': 'Specifies how changes to the agreement can be made.',
                'categories': ['general']
            }
        }
        
        missing = []
        
        # Check if confidentiality clauses exist
        if 'confidentiality' not in found_categories:
            missing.append({
                'clause_name': 'Confidentiality Agreement',
                'description': 'Protects sensitive information shared between parties',
                'importance_level': 'important',
                'why_important': 'Essential for protecting business secrets and proprietary information.'
            })
        
        # Check for dispute resolution
        if 'dispute_resolution' not in found_categories:
            missing.append({
                'clause_name': 'Dispute Resolution',
                'description': 'Defines how disagreements will be resolved (arbitration, mediation, litigation)',
                'importance_level': 'recommended',
                'why_important': 'Provides clear process for resolving conflicts and can save time and money.'
            })
        
        return missing
    
    def answer_clause_question(self, question, clause_text, document_context):
        """
        Answer a question about a specific clause
        
        Args:
            question: User's question
            clause_text: The clause text
            document_context: Context about the document
        
        Returns:
            dict with answer and confidence
        """
        system_instruction = """You are a helpful legal assistant. Answer questions about legal clauses in clear, simple language. Always remind users this is not legal advice."""

        prompt = f"""Answer this question about a legal clause:

Question: {question}

Clause: {clause_text}

Context: {document_context}

Provide a JSON response:
{{
  "answer": "Clear, simple answer to the question",
  "confidence": "high|medium|low"
}}

Keep answer concise (3-5 sentences). End with reminder that this is not legal advice."""

        result = self.gemini.generate_structured_content(prompt, system_instruction, temperature=0.6)
        
        if result and isinstance(result, dict):
            answer = result.get('answer', '')
            if 'not legal advice' not in answer.lower():
                answer += "\n\nIMPORTANT: This is not legal advice. Consult a licensed attorney for legal guidance."
            
            return {
                'answer': answer,
                'confidence': result.get('confidence', 'medium')
            }
        
        return {
            'answer': 'I apologize, but I was unable to generate a response. This is not legal advice - please consult an attorney.',
            'confidence': 'low'
        }
