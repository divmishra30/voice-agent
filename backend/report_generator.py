"""Report Generator - Creates Quality & Summary Reports for WC2 Calls."""
import json
from datetime import datetime
from typing import Dict, List


class ReportGenerator:
    """Generate post-call quality and summary reports."""
    
    def __init__(self):
        pass
    
    def generate_report(self, session_state, sop_data: Dict) -> Dict:
        """
        Generate a comprehensive quality report for a completed call.
        
        Args:
            session_state: SessionState object with call data
            sop_data: The SOP definition used for the call
            
        Returns:
            Dictionary containing the quality report
        """
        checklist = session_state.checklist
        checklist_defs = sop_data.get("checklist_definitions", {})
        
        # Calculate completion metrics
        total_items = len(checklist)
        completed_items = sum(1 for v in checklist.values() if v)
        completion_percentage = (completed_items / total_items * 100) if total_items > 0 else 0
        
        # Determine quality grade
        if completion_percentage >= 90:
            quality_grade = "Excellent"
        elif completion_percentage >= 75:
            quality_grade = "Good"
        elif completion_percentage >= 50:
            quality_grade = "Satisfactory"
        else:
            quality_grade = "Needs Improvement"
        
        # Build checklist validation
        checklist_validation = []
        for item_key, item_desc in checklist_defs.items():
            status = "✅ Completed" if checklist.get(item_key, False) else "❌ Not Covered"
            checklist_validation.append({
                "item": item_desc,
                "status": status,
                "completed": checklist.get(item_key, False)
            })
        
        # Calculate call duration
        duration_minutes = (datetime.now() - session_state.start_time).total_seconds() / 60
        
        # Build report
        report = {
            "session_id": session_state.session_id,
            "call_type": "Welcome Call 2 (WC2)",
            "customer_profile": session_state.profile.capitalize(),
            "call_date": session_state.start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_minutes": round(duration_minutes, 2),
            
            "quality_metrics": {
                "completion_percentage": round(completion_percentage, 1),
                "quality_grade": quality_grade,
                "total_checklist_items": total_items,
                "completed_items": completed_items,
                "pending_items": total_items - completed_items
            },
            
            "checklist_validation": checklist_validation,
            
            "conversation_summary": {
                "total_exchanges": len(session_state.transcript),
                "topics_covered": self._extract_topics_covered(session_state, sop_data),
                "holds_occurred": len(session_state.context_stack)
            },
            
            "recommendations": self._generate_recommendations(checklist, checklist_defs),
            
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        return report
    
    def _extract_topics_covered(self, session_state, sop_data: Dict) -> List[str]:
        """Extract which topics were discussed based on completed checklist items."""
        topics = []
        profile_data = sop_data.get("profiles", {}).get(session_state.profile, {})
        workflow = profile_data.get("workflow", [])
        
        for step in workflow:
            item_key = step.get("checklist_item")
            if item_key and session_state.checklist.get(item_key, False):
                topics.append(step.get("action", "Unknown Topic"))
        
        return topics
    
    def _generate_recommendations(self, checklist: Dict, checklist_defs: Dict) -> List[str]:
        """Generate recommendations based on incomplete items."""
        recommendations = []
        
        incomplete_items = [
            checklist_defs[key] 
            for key, completed in checklist.items() 
            if not completed and key in checklist_defs
        ]
        
        if not incomplete_items:
            recommendations.append("✅ All mandatory checklist items were covered. Excellent call quality!")
        else:
            recommendations.append(f"⚠️ {len(incomplete_items)} checklist item(s) were not covered:")
            for item in incomplete_items[:3]:  # Show top 3
                recommendations.append(f"  • {item}")
            
            if len(incomplete_items) > 3:
                recommendations.append(f"  • ... and {len(incomplete_items) - 3} more")
        
        return recommendations
    
    def format_report_markdown(self, report: Dict) -> str:
        """Format the report as a readable markdown document."""
        md = f"""# Welcome Call Quality Report

## Call Information
- **Session ID**: {report['session_id']}
- **Call Type**: {report['call_type']}
- **Customer Profile**: {report['customer_profile']}
- **Date**: {report['call_date']}
- **Duration**: {report['duration_minutes']} minutes

---

## Quality Metrics
- **Completion Rate**: {report['quality_metrics']['completion_percentage']}%
- **Quality Grade**: {report['quality_metrics']['quality_grade']}
- **Items Completed**: {report['quality_metrics']['completed_items']}/{report['quality_metrics']['total_checklist_items']}

---

## Checklist Validation

"""
        for item in report['checklist_validation']:
            md += f"- {item['status']} - {item['item']}\n"
        
        md += f"""
---

## Conversation Summary
- **Total Exchanges**: {report['conversation_summary']['total_exchanges']}
- **Holds/Context Switches**: {report['conversation_summary']['holds_occurred']}

### Topics Covered:
"""
        for topic in report['conversation_summary']['topics_covered']:
            md += f"- {topic}\n"
        
        md += "\n---\n\n## Recommendations\n\n"
        for rec in report['recommendations']:
            md += f"{rec}\n"
        
        md += f"\n---\n\n*Report generated at: {report['generated_at']}*\n"
        
        return md


# Global instance
report_generator = ReportGenerator()
