"""SOP Generator - Analyzes call transcripts and generates structured SOPs."""
import pandas as pd
import json
from pathlib import Path
from typing import Dict, List, Any
from llm_client import llm_client


class SOPGenerator:
    """Generate SOPs from call transcripts."""
    
    def __init__(self, csv_path: str):
        """
        Initialize SOP Generator.
        
        Args:
            csv_path: Path to call transcriptions CSV file
        """
        self.csv_path = csv_path
        self.df = None
        self.intents = {}
        
    def load_transcripts(self):
        """Load and preprocess call transcripts from CSV."""
        print(f"Loading transcripts from {self.csv_path}...")
        self.df = pd.read_csv(self.csv_path)
        print(f"Loaded {len(self.df)} call transcripts")
        
        # Display columns for debugging
        print(f"Columns: {list(self.df.columns)}")
        
    def categorize_by_disposition(self) -> Dict[str, pd.DataFrame]:
        """
        Categorize calls by disposition.
        
        Returns:
            Dictionary mapping disposition to filtered dataframe
        """
        if 'Call Disposition' not in self.df.columns:
            print("Warning: 'Call Disposition' column not found")
            return {}
        
        # Group by disposition
        dispositions = {}
        for disposition in self.df['Call Disposition'].unique():
            if pd.notna(disposition):
                dispositions[disposition] = self.df[
                    self.df['Call Disposition'] == disposition
                ]
        
        print(f"\nFound {len(dispositions)} unique dispositions:")
        for disp, df in dispositions.items():
            print(f"  - {disp}: {len(df)} calls")
        
        return dispositions
    
    def extract_patterns(self, transcripts: pd.DataFrame) -> Dict[str, Any]:
        """
        Extract patterns from a set of transcripts.
        
        Args:
            transcripts: DataFrame of transcripts
            
        Returns:
            Dictionary containing extracted patterns
        """
        # Combine sample transcripts (limit to avoid token limits)
        sample_size = min(20, len(transcripts))
        sample_transcripts = transcripts.head(sample_size)
        
        # Create combined text from transcripts and summaries
        combined_text = ""
        for idx, row in sample_transcripts.iterrows():
            if pd.notna(row.get('Call Transcript')):
                combined_text += f"\n--- Call {idx} ---\n"
                combined_text += f"Transcript: {row['Call Transcript'][:2000]}\n"  # Limit length
                if pd.notna(row.get('Summary')):
                    combined_text += f"Summary: {row['Summary']}\n"
        
        return combined_text
    
    def generate_sop_for_disposition(
        self,
        disposition: str,
        transcripts: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Generate SOP for a specific disposition.
        
        Args:
            disposition: Call disposition category
            transcripts: DataFrame of transcripts for this disposition
            
        Returns:
            Structured SOP dictionary
        """
        print(f"\nGenerating SOP for: {disposition}")
        print(f"Analyzing {len(transcripts)} calls...")
        
        # Extract patterns from transcripts
        combined_transcripts = self.extract_patterns(transcripts)
        
        # Create specific prompt for SOP generation
        prompt = f"""Analyze these IndiaMART customer service call transcripts for disposition: "{disposition}"

{combined_transcripts}

Create a structured SOP in JSON format with:
1. "intent": Brief name for this use case
2. "description": What this SOP covers
3. "common_triggers": List of phrases/keywords that indicate this intent
4. "workflow": Step-by-step decision tree as a list of steps
5. "best_practices": Key tips from successful calls
6. "common_issues": Problems to watch out for

Each workflow step should have:
- "step_number": Integer
- "action": What to do
- "agent_says": Sample things agent might say
- "user_might_say": Common user responses
- "next_step": What to do based on user response

Return ONLY valid JSON, no markdown formatting."""
        
        # Get SOP from LLM
        response = llm_client.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            model="anthropic/claude-sonnet-4",
            temperature=0.3,
            max_tokens=3000
        )
        
        # Try to parse as JSON
        try:
            # Remove markdown code blocks if present
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()
            
            sop = json.loads(response)
            sop["disposition"] = disposition
            sop["sample_count"] = len(transcripts)
            return sop
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}")
            print(f"Response: {response[:500]}")
            # Return a basic structure
            return {
                "disposition": disposition,
                "intent": disposition.lower().replace(" ", "_"),
                "description": f"SOP for {disposition}",
                "raw_analysis": response,
                "sample_count": len(transcripts)
            }
    
    def generate_all_sops(self, output_dir: str = "../sops"):
        """
        Generate SOPs for all dispositions and save to files.
        
        Args:
            output_dir: Directory to save SOP files
        """
        # Create output directory
        output_path = Path(self.csv_path).parent / output_dir
        output_path.mkdir(exist_ok=True)
        
        print(f"\n{'='*60}")
        print("Starting SOP Generation")
        print(f"{'='*60}")
        
        # Load transcripts
        self.load_transcripts()
        
        # Categorize by disposition
        dispositions = self.categorize_by_disposition()
        
        if not dispositions:
            print("No dispositions found. Generating single SOP from all data.")
            all_sop = self.generate_sop_for_disposition(
                "General",
                self.df
            )
            
            output_file = output_path / "general_sop.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(all_sop, f, indent=2, ensure_ascii=False)
            print(f"\nSaved SOP to: {output_file}")
            return
        
        # Focus on key dispositions for prototype
        key_dispositions = [
            "Add/Edit/Delete Products",
            # We can add more if needed
        ]
        
        all_sops = {}
        
        for disposition in key_dispositions:
            if disposition in dispositions:
                sop = self.generate_sop_for_disposition(
                    disposition,
                    dispositions[disposition]
                )
                
                # Save individual SOP
                filename = disposition.lower().replace("/", "_").replace(" ", "_")
                output_file = output_path / f"{filename}_sop.json"
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(sop, f, indent=2, ensure_ascii=False)
                
                print(f"✓ Saved SOP to: {output_file}")
                
                all_sops[disposition] = sop
        
        # Create combined knowledge base
        kb_file = output_path / "knowledge_base.json"
        with open(kb_file, 'w', encoding='utf-8') as f:
            json.dump(all_sops, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Saved combined knowledge base to: {kb_file}")
        
        # Create markdown summary
        md_content = self._create_markdown_summary(all_sops)
        md_file = output_path / "knowledge_base.md"
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(md_content)
        
        print(f"✓ Saved markdown summary to: {md_file}")
        
        print(f"\n{'='*60}")
        print("SOP Generation Complete!")
        print(f"{'='*60}\n")
    
    def _create_markdown_summary(self, sops: Dict[str, Dict]) -> str:
        """Create a markdown summary of all SOPs."""
        md = "# IndiaMART Voice Agent - Knowledge Base\n\n"
        md += "Auto-generated from call transcripts\n\n"
        md += "---\n\n"
        
        for disposition, sop in sops.items():
            md += f"## {disposition}\n\n"
            
            if "description" in sop:
                md += f"**Description:** {sop['description']}\n\n"
            
            if "common_triggers" in sop:
                md += "**Common Triggers:**\n"
                for trigger in sop["common_triggers"]:
                    md += f"- {trigger}\n"
                md += "\n"
            
            if "workflow" in sop:
                md += "**Workflow:**\n\n"
                for step in sop["workflow"]:
                    md += f"{step.get('step_number', '?')}. **{step.get('action', 'Unknown')}**\n"
                    if "agent_says" in step:
                        md += f"   - Agent: _{step['agent_says']}_\n"
                    if "user_might_say" in step:
                        md += f"   - User: _{step['user_might_say']}_\n"
                    md += "\n"
            
            if "best_practices" in sop:
                md += "**Best Practices:**\n"
                for practice in sop["best_practices"]:
                    md += f"- {practice}\n"
                md += "\n"
            
            md += "---\n\n"
        
        return md


if __name__ == "__main__":
    # Run SOP generation
    csv_path = "../data/Call Transcriptions - IM Hackathon - Transciption.csv"
    
    generator = SOPGenerator(csv_path)
    generator.generate_all_sops()
