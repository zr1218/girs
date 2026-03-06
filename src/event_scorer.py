"""
Event Scorer for GIRS

This module implements the Three Rulers methodology:
1. Power Dimension: Country power involved
2. Structure Dimension: Event type impact on world order
3. Connectivity Dimension: Event propagation scope
"""

import pandas as pd
from typing import Dict, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


# Country power weights (simplified)
COUNTRY_POWER = {
    'USA': 10.0, 'CHN': 9.5, 'RUS': 8.0, 'GBR': 7.0,
    'FRA': 6.5, 'DEU': 6.5, 'JPN': 6.0, 'IND': 5.5,
    'BRA': 5.0, 'AUS': 4.5, 'CAN': 4.5, 'KOR': 4.5,
    'ITA': 4.0, 'ESP': 3.5, 'MEX': 3.5, 'IDN': 3.5,
    'SAU': 3.5, 'TUR': 3.5, 'CHE': 3.0, 'NLD': 3.0,
    'POL': 2.5, 'SWE': 2.5, 'BEL': 2.5, 'NOR': 2.5,
    'AUT': 2.0, 'IRE': 2.0, 'ZAF': 2.0, 'ARG': 2.0,
    'UKR': 1.5, 'ISR': 1.5, 'PAK': 1.5, 'IRN': 1.5,
    'PRK': 1.0, 'IRQ': 1.0, 'SYR': 1.0, 'VEN': 1.0,
}

# Event type structural impact weights
STRUCTURE_IMPACT = {
    # Highest impact: Regime change, war, major treaties
    '14': 9.0, '15': 8.5,  # Executive events
    '20': 10.0, '21': 9.0, '22': 10.0,  # Conflict
    '12': 8.5,  # Treaty
    
    # High impact: Sanctions, threats, major cooperation
    '04': 7.0, '05': 7.5, '06': 8.0,  # Aid
    '07': 8.0, '08': 7.0, '09': 8.5,  # Threats/Sanctions
    '11': 6.5,  # Positive cooperation
    
    # Medium impact: Diplomacy
    '01': 3.0, '02': 4.0, '03': 5.0,  # Comments/Consult
    '10': 6.0,  # Accuse
    
    # Lower impact: Routine events
    '13': 2.0, '16': 4.0, '17': 4.0,
    '18': 2.0, '19': 2.0,
}

# Regional weights
REGION_WEIGHTS = {
    'US': 1.5, 'CN': 1.5, 'RU': 1.3,  # Major powers
    'EU': 1.2, 'ME': 1.2,  # Regions with high activity
    'AS': 1.0, 'AF': 0.8, 'SA': 0.8, 'OC': 0.5,
}


@dataclass
class ScoredEvent:
    """Scored event with all three ruler measurements."""
    event_id: str
    date: str
    actor1: str
    actor2: str
    event_type: str
    
    # Ruler scores (0-10)
    power_score: float
    structure_score: float
    connectivity_score: float
    
    # Market verification
    market_shock: float = 0.0
    
    # Final rating
    total_score: float = 0.0
    star_rating: str = ""
    
    def __repr__(self):
        return f"<ScoredEvent {self.event_id}: {self.star_rating}>"


class EventScorer:
    """
    Main scorer implementing the Three Rulers methodology.
    
    Three Rulers:
    1. Power Dimension: Power of countries involved
    2. Structure Dimension: Event type's impact on world order
    3. Connectivity Dimension: Event's international propagation
    """
    
    def __init__(
        self,
        w_power: float = 0.3,
        w_structure: float = 0.4,
        w_connectivity: float = 0.2,
        w_market: float = 0.1
    ):
        """
        Initialize scorer with weights.
        
        Args:
            w_power: Weight for power dimension
            w_structure: Weight for structure dimension
            w_connectivity: Weight for connectivity dimension
            w_market: Weight for market verification
        """
        self.w_power = w_power
        self.w_structure = w_structure
        self.w_connectivity = w_connectivity
        self.w_market = w_market
        
    def compute_power_score(self, actor1: str, actor2: str) -> float:
        """
        Ruler 1: Compute power dimension score.
        
        Args:
            actor1: First actor code
            actor2: Second actor code
            
        Returns:
            Score 0-10
        """
        power1 = COUNTRY_POWER.get(actor1, 1.0)
        power2 = COUNTRY_POWER.get(actor2, 1.0)
        
        # Combined power (log scale for large differences)
        combined = (power1 + power2) / 2
        
        # Normalize to 0-10
        return min(combined, 10.0)
    
    def compute_structure_score(self, event_code: str) -> float:
        """
        Ruler 2: Compute structure dimension score.
        
        Args:
            event_code: CAMEO event code
            
        Returns:
            Score 0-10
        """
        return STRUCTURE_IMPACT.get(str(event_code), 2.0)
    
    def compute_connectivity_score(
        self, 
        actor1: str, 
        actor2: str,
        mentions: int,
        sources: int,
        country: str
    ) -> float:
        """
        Ruler 3: Compute connectivity dimension score.
        
        Args:
            actor1: First actor
            actor2: Second actor  
            mentions: Number of media mentions
            sources: Number of sources
            country: Country code
            
        Returns:
            Score 0-10
        """
        # Base: Are actors from different regions?
        region1 = self._get_region(actor1)
        region2 = self._get_region(actor2)
        cross_regional = 1.0 if region1 != region2 else 0.5
        
        # Mention velocity (normalized)
        mention_score = min(mentions / 200, 1.0) * 3
        
        # Source diversity
        source_score = min(sources / 15, 1.0) * 2
        
        # Regional weight
        region_weight = REGION_WEIGHTS.get(country, 1.0)
        
        # Combined score
        total = (cross_regional + mention_score + source_score) * region_weight
        
        return min(total, 10.0)
    
    def _get_region(self, country_code: str) -> str:
        """Map country to region."""
        us_codes = ['USA', 'CAN', 'MEX']
        eu_codes = ['GBR', 'FRA', 'DEU', 'ITA', 'ESP', 'POL', 'BEL', 'NLD', 'SWE']
        as_codes = ['CHN', 'JPN', 'KOR', 'IND', 'IDN', 'TUR', 'SAU', 'ISR']
        ru_codes = ['RUS', 'UKR', 'IRN', 'PAK', 'PRK']
        other = ['BRA', 'AUS', 'ZAF', 'ARG']
        
        if country_code in us_codes:
            return 'US'
        elif country_code in eu_codes:
            return 'EU'
        elif country_code in as_codes:
            return 'AS'
        elif country_code in ru_codes:
            return 'RU'
        elif country_code in other:
            return 'OT'
        return 'OT'
    
    def compute_star_rating(self, total_score: float) -> str:
        """
        Convert total score to star rating.
        
        Args:
            total_score: Weighted total score
            
        Returns:
            Star rating string (e.g., "★★★")
        """
        if total_score >= 8.0:
            return "★★★"  # World order altering
        elif total_score >= 6.0:
            return "★★☆"  # Significant
        elif total_score >= 4.0:
            return "★★☆"  # Notable
        elif total_score >= 2.0:
            return "★☆☆"  # Minor
        else:
            return "☆☆☆"  # Negligible
    
    def score_event(
        self,
        event: Dict,
        market_shock: float = 0.0
    ) -> ScoredEvent:
        """
        Score a single event using all three rulers.
        
        Args:
            event: Event dictionary from GDELT processor
            market_shock: Market verification score (0-10)
            
        Returns:
            ScoredEvent object
        """
        # Ruler 1: Power
        power_score = self.compute_power_score(
            event.get('actor1', ''),
            event.get('actor2', '')
        )
        
        # Ruler 2: Structure
        structure_score = self.compute_structure_score(
            event.get('event_code', '')
        )
        
        # Ruler 3: Connectivity
        connectivity_score = self.compute_connectivity_score(
            event.get('actor1', ''),
            event.get('actor2', ''),
            event.get('mentions', 0),
            event.get('sources', 0),
            event.get('country', '')
        )
        
        # Calculate weighted total
        total = (
            self.w_power * power_score +
            self.w_structure * structure_score +
            self.w_connectivity * connectivity_score +
            self.w_market * market_shock
        )
        
        scored = ScoredEvent(
            event_id=event.get('event_id', ''),
            date=event.get('date', ''),
            actor1=event.get('actor1', ''),
            actor2=event.get('actor2', ''),
            event_type=event.get('event_type', ''),
            power_score=power_score,
            structure_score=structure_score,
            connectivity_score=connectivity_score,
            market_shock=market_shock,
            total_score=total,
            star_rating=self.compute_star_rating(total)
        )
        
        return scored
    
    def score_events(
        self, 
        events: List[Dict],
        market_data: Dict = None
    ) -> List[ScoredEvent]:
        """
        Score multiple events.
        
        Args:
            events: List of event dictionaries
            market_data: Optional market data for verification
            
        Returns:
            List of ScoredEvent objects, sorted by score
        """
        scored_events = []
        
        for event in events:
            # Get market shock if available
            market_shock = 0.0
            if market_data:
                event_key = f"{event.get('actor1')}_{event.get('actor2')}"
                market_shock = market_data.get(event_key, 0.0)
            
            scored = self.score_event(event, market_shock)
            scored_events.append(scored)
        
        # Sort by total score descending
        scored_events.sort(key=lambda x: x.total_score, reverse=True)
        
        return scored_events
    
    def get_top_rated_events(
        self, 
        events: List[Dict],
        min_rating: str = "★☆☆",
        top_n: int = 5
    ) -> List[ScoredEvent]:
        """
        Get top rated events.
        
        Args:
            events: List of events to score
            min_rating: Minimum star rating to include
            top_n: Number of events to return
            
        Returns:
            Top scored events
        """
        scored = self.score_events(events)
        
        # Filter by minimum rating
        rating_order = {"☆☆☆": 0, "★☆☆": 1, "★★☆": 2, "★★★": 3}
        min_level = rating_order.get(min_rating, 0)
        
        filtered = [
            e for e in scored 
            if rating_order.get(e.star_rating, 0) >= min_level
        ]
        
        return filtered[:top_n]


if __name__ == "__main__":
    # Test scorer
    scorer = EventScorer()
    
    test_events = [
        {
            'event_id': '123',
            'date': '2024-02-24',
            'actor1': 'USA',
            'actor2': 'CHN',
            'event_code': '07',
            'event_type': 'Threaten',
            'mentions': 150,
            'sources': 12,
            'country': 'US'
        },
        {
            'event_id': '124',
            'date': '2024-02-24',
            'actor1': 'RUS',
            'actor2': 'UKR',
            'event_code': '20',
            'event_type': 'Conflict',
            'mentions': 500,
            'sources': 20,
            'country': 'RU'
        }
    ]
    
    results = scorer.score_events(test_events)
    
    print("Scored Events:")
    print("=" * 60)
    for event in results:
        print(f"\n{event.event_type}")
        print(f"  {event.actor1} → {event.actor2}")
        print(f"  Power: {event.power_score:.1f} | Structure: {event.structure_score:.1f}")
        print(f"  Connectivity: {event.connectivity_score:.1f}")
        print(f"  TOTAL: {event.total_score:.2f} {event.star_rating}")
