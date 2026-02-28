import json


class VisualGenerator:
    """Generate visual aids for legal clauses"""
    
    @staticmethod
    def should_generate_visual(clause_category, clause_data):
        """
        Determine if a visual aid would be helpful
        
        Args:
            clause_category: Category of the clause
            clause_data: Clause information
        
        Returns:
            bool indicating if visual should be generated
        """
        # Generate visuals for payment and termination clauses
        visual_categories = ['payment', 'term_termination']
        return clause_category in visual_categories
    
    @staticmethod
    def generate_payment_timeline(payment_data):
        """
        Generate a payment timeline visual
        
        Args:
            payment_data: Payment clause information
        
        Returns:
            dict with visual_type and visual_data (SVG)
        """
        # Simple text-based timeline description
        # In a full implementation, this would generate an actual SVG
        timeline = {
            'type': 'timeline',
            'description': 'Payment Schedule',
            'milestones': [
                {'label': 'Contract Start', 'amount': '50% upfront', 'timing': 'Day 0'},
                {'label': 'Project Completion', 'amount': '50% final', 'timing': 'Upon delivery'}
            ]
        }
        
        return {
            'visual_type': 'timeline',
            'visual_data': timeline,
            'description': 'Payment schedule timeline showing when payments are due'
        }
    
    @staticmethod
    def generate_termination_flowchart(termination_data):
        """
        Generate a termination process flowchart
        
        Args:
            termination_data: Termination clause information
        
        Returns:
            dict with visual_type and visual_data
        """
        # Simple flowchart structure
        flowchart = {
            'type': 'flowchart',
            'description': 'Termination Process',
            'steps': [
                {'step': 1, 'action': 'Notice Period Begins', 'duration': '30 days'},
                {'step': 2, 'action': 'Parties Negotiate', 'duration': 'During notice'},
                {'step': 3, 'action': 'Contract Terminates', 'duration': 'End of notice'},
                {'step': 4, 'action': 'Final Settlement', 'duration': 'Within 15 days'}
            ]
        }
        
        return {
            'visual_type': 'flowchart',
            'visual_data': flowchart,
            'description': 'Step-by-step termination process'
        }
