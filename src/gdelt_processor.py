"""
GDELT Data Processor for GIRS

This module handles:
- Fetching events from GDELT Project
- Filtering high-impact events
- Computing Goldstein scale deviations
- Preparing data for impact scoring
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class GDELTProcessor:
    """Processor for GDELT global event data."""
    
    # High-impact event codes (subset of CAMEO codes)
    HIGH_IMPACT_CODES = {
        # Government changes
        '14': 'Executive restriction', '15': 'Executive respect',
        '16': 'Military restriction', '17': 'Military respect',
        
        # Conflict events
        '20': 'Conflict', '21': 'Conflict, nonviolent',
        '22': 'Conflict, violent',
        
        # Cooperation
        '04': 'Aid', '05': 'Aid, offer',
        '06': 'Aid, reject',
        
        # Diplomacy
        '01': 'Comment', '02': 'Express intent to cooperate',
        '03': 'Consult',
        
        # Sanctions and threats
        '07': 'Threaten', '08': 'Protest',
        '09': 'Sanction',
        
        # Treaties and agreements
        '10': 'Accuse', '11': 'Positive cooperation',
        '12': 'Treaty',
    }
    
    def __init__(self, num_min_records: int = 500):
        """
        Initialize GDELT processor.
        
        Args:
            num_min_records: Minimum number of events to fetch per query
        """
        self.num_min_records = num_min_records
        self.base_url = "https://api.gdeltproject.org/api/v2/doc/doc"
        
    def fetch_events(
        self, 
        mode: str = "artlist",
        format_type: str = "json",
        max_records: int = 500,
        source_country: Optional[str] = None
    ) -> List[Dict]:
        """
        Fetch events from GDELT API.
        
        Args:
            mode: Query mode (artlist, timelinevol)
            format_type: Output format (json, csv)
            max_records: Maximum number of records to fetch
            source_country: Filter by source country (ISO 2-letter code)
            
        Returns:
            List of event dictionaries
        """
        params = {
            "query": source_country if source_country else "transparency",
            "mode": mode,
            "format": format_type,
            "maxrecords": max_records,
            "sort": "DateDesc"
        }
        
        try:
            response = requests.get(self.base_url, params=params, timeout=30)
            response.raise_for_status()
            
            if format_type == "json":
                data = response.json()
                return data.get('articles', []) if 'articles' in data else []
            return []
            
        except requests.RequestException as e:
            logger.error(f"Failed to fetch GDELT data: {e}")
            return []
    
    def fetch_from_bigquery_mock(self, date: str = None) -> pd.DataFrame:
        """
        Mock function for GDELT BigQuery data.
        
        In production, this would query Google BigQuery.
        For now, returns sample data structure.
        
        Args:
            date: Date in YYYY-MM-DD format, defaults to yesterday
            
        Returns:
            DataFrame with event data
        """
        if date is None:
            date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
            
        # Sample schema matching GDELT 2.0
        sample_data = {
            'GLOBALEVENTID': [f"{date.replace('-','')}000{i}" for i in range(10)],
            'SQLDATE': [date] * 10,
            'Actor1Code': ['USA', 'CHN', 'RUS', 'GBR', 'FRA'] * 2,
            'Actor2Code': ['CHN', 'USA', 'UKR', 'DEU', 'USA'] * 2,
            'EventCode': ['03', '07', '12', '20', '04', '08', '11', '14', '05', '09'],
            ' GoldsteinScale': [2.5, -3.0, 5.0, -8.0, 3.0, -2.0, 4.0, -1.5, 2.0, -4.0],
            'AvgTone': [-0.5, -5.0, 3.0, -7.5, 1.0, -3.0, 4.5, -2.0, 2.5, -6.0],
            'NumMentions': [100, 50, 200, 150, 80, 30, 120, 60, 90, 40],
            'NumSources': [10, 8, 15, 12, 9, 5, 11, 7, 8, 6],
            'ActionGeo_CountryCode': ['US', 'CN', 'RU', 'GB', 'FR', 'DE', 'UA', 'JP', 'IN', 'BR']
        }
        
        df = pd.DataFrame(sample_data)
        
        # Add event type mapping
        df['EventType'] = df['EventCode'].map(
            lambda x: self.HIGH_IMPACT_CODES.get(str(x), 'Other')
        )
        
        return df
    
    def filter_high_impact_events(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Filter events to keep only high-impact ones.
        
        Args:
            df: DataFrame with GDELT events
            
        Returns:
            Filtered DataFrame
        """
        if df.empty:
            return df
            
        # Filter by event code
        high_impact_codes = set(self.HIGH_IMPACT_CODES.keys())
        mask = df['EventCode'].astype(str).isin(high_impact_codes)
        
        # Also keep events with high mention count
        mention_threshold = df['NumMentions'].quantile(0.75)
        mask = mask | (df['NumMentions'] >= mention_threshold)
        
        return df[mask].copy()
    
    def compute_goldstein_deviation(
        self, 
        df: pd.DataFrame, 
        actor_pair_baseline: Dict = None
    ) -> pd.DataFrame:
        """
        Compute Goldstein scale deviation from baseline.
        
        Args:
            df: DataFrame with events
            actor_pair_baseline: Historical baseline per actor pair
            
        Returns:
            DataFrame with deviation scores
        """
        if df.empty:
            return df
            
        # Simple deviation: absolute value of Goldstein scale
        # In production, compare against historical baseline per actor pair
        df['GoldsteinDeviation'] = df[' GoldsteinScale'].abs()
        
        # Normalize to 0-10 scale
        max_dev = df['GoldsteinDeviation'].max()
        if max_dev > 0:
            df['GoldsteinDeviation'] = (df['GoldsteinDeviation'] / max_dev) * 10
            
        return df
    
    def rank_events(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Rank events by impact potential.
        
        Args:
            df: DataFrame with processed events
            
        Returns:
            DataFrame with impact scores
        """
        if df.empty:
            return df
            
        # Calculate composite impact score
        # Factors: Goldstein deviation, mention count, source diversity
        df['MentionScore'] = df['NumMentions'] / df['NumMentions'].max() * 5
        df['SourceScore'] = df['NumSources'] / df['NumSources'].max() * 3
        df['ToneScore'] = df['AvgTone'].abs() / df['AvgTone'].abs().max() * 2
        
        df['ImpactScore'] = (
            df['GoldsteinDeviation'] + 
            df['MentionScore'] + 
            df['SourceScore'] + 
            df['ToneScore']
        )
        
        # Sort by impact score
        df = df.sort_values('ImpactScore', ascending=False)
        
        return df
    
    def get_top_events(self, date: str = None, top_n: int = 10) -> pd.DataFrame:
        """
        Get top impact events for a given date.
        
        Args:
            date: Date in YYYY-MM-DD format
            top_n: Number of top events to return
            
        Returns:
            DataFrame with top events
        """
        # Fetch raw events
        df = self.fetch_from_bigquery_mock(date)
        
        if df.empty:
            return df
            
        # Process pipeline
        df = self.filter_high_impact_events(df)
        df = self.compute_goldstein_deviation(df)
        df = self.rank_events(df)
        
        return df.head(top_n)
    
    def to_structured_output(self, df: pd.DataFrame) -> List[Dict]:
        """
        Convert DataFrame to structured event list for scoring.
        
        Args:
            df: Processed events DataFrame
            
        Returns:
            List of event dictionaries
        """
        if df.empty:
            return []
            
        return df.apply(lambda row: {
            'event_id': str(row['GLOBALEVENTID']),
            'date': str(row['SQLDATE']),
            'actor1': row['Actor1Code'],
            'actor2': row['Actor2Code'],
            'event_code': str(row['EventCode']),
            'event_type': row['EventType'],
            'goldstein': float(row[' GoldsteinScale']),
            'goldstein_deviation': float(row['GoldsteinDeviation']),
            'tone': float(row['AvgTone']),
            'mentions': int(row['NumMentions']),
            'sources': int(row['NumSources']),
            'country': row['ActionGeo_CountryCode'],
            'impact_score': float(row['ImpactScore'])
        }, axis=1).tolist()


# Example usage
if __name__ == "__main__":
    processor = GDELTProcessor()
    
    # Get today's top events
    top_events = processor.get_top_events(top_n=5)
    
    print("Top 5 Global Events Today:")
    print("=" * 50)
    
    for idx, row in top_events.iterrows():
        print(f"\n{idx + 1}. {row['EventType']}")
        print(f"   Actors: {row['Actor1Code']} → {row['Actor2Code']}")
        print(f"   Impact Score: {row['ImpactScore']:.2f}")
        print(f"   Goldstein: {row[' GoldsteinScale']:.1f}")
        print(f"   Mentions: {row['NumMentions']}")
