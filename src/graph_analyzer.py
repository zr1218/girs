"""
Graph Analyzer for GIRS

This module implements network analysis for Ruler 3:
- Building international relations graph
- Computing centrality metrics
- Detecting network changes over time
"""

import networkx as nx
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class GraphAnalyzer:
    """
    Network analysis for international relations.
    
    Implements Ruler 3 (Connectivity Dimension):
    - Node centrality
    - Graph propagation
    - Topological stress detection
    """
    
    def __init__(self):
        """Initialize graph analyzer."""
        self.graph = nx.DiGraph()
        self.history = []  # Store historical graphs
        self.country_metadata = {}
        
    def add_event(
        self, 
        actor1: str, 
        actor2: str, 
        event_type: str,
        goldstein: float,
        weight: float = 1.0
    ):
        """
        Add event to the graph.
        
        Args:
            actor1: First actor (source)
            actor2: Second actor (target)
            event_type: Type of event
            goldstein: Goldstein scale value
            weight: Event weight
        """
        if self.graph.has_edge(actor1, actor2):
            # Update existing edge
            data = self.graph[actor1][actor2]
            data['event_count'] += 1
            data['total_goldstein'] += goldstein
            data['avg_goldstein'] = (
                data['total_goldstein'] / data['event_count']
            )
            data['weight'] += weight
            
            # Update event types
            if event_type not in data['event_types']:
                data['event_types'].append(event_type)
        else:
            # Create new edge
            self.graph.add_edge(
                actor1, actor2,
                event_count=1,
                total_goldstein=goldstein,
                avg_goldstein=goldstein,
                weight=weight,
                event_types=[event_type],
                last_update=datetime.now()
            )
            
        # Ensure nodes exist
        if actor1 not in self.graph.nodes():
            self.graph.add_node(actor1)
        if actor2 not in self.graph.nodes():
            self.graph.add_node(actor2)
    
    def compute_centrality(self) -> Dict[str, float]:
        """
        Compute PageRank centrality for all nodes.
        
        Returns:
            Dictionary of country -> centrality score
        """
        if not self.graph.nodes():
            return {}
            
        try:
            # Use PageRank for influence measurement
            pagerank = nx.pagerank(self.graph, weight='weight')
            return pagerank
        except Exception as e:
            logger.error(f"Failed to compute centrality: {e}")
            return {}
    
    def compute_betweenness(self) -> Dict[str, float]:
        """
        Compute betweenness centrality (bridge countries).
        
        Returns:
            Dictionary of country -> betweenness score
        """
        if not self.graph.nodes():
            return {}
            
        try:
            betweenness = nx.betweenness_centrality(self.graph, weight='weight')
            return betweenness
        except Exception as e:
            logger.error(f"Failed to compute betweenness: {e}")
            return {}
    
    def compute_degree_centrality(self) -> Dict[str, float]:
        """
        Compute degree centrality.
        
        Returns:
            Dictionary of country -> degree score
        """
        if not self.graph.nodes():
            return {}
            
        try:
            in_degree = nx.in_degree_centrality(self.graph)
            out_degree = nx.out_degree_centrality(self.graph)
            
            # Combined degree centrality
            degree = {}
            for node in self.graph.nodes():
                degree[node] = in_degree.get(node, 0) + out_degree.get(node, 0)
                
            return degree
        except Exception as e:
            logger.error(f"Failed to compute degree centrality: {e}")
            return {}
    
    def detect_centrality_change(
        self, 
        previous: Dict[str, float], 
        current: Dict[str, float],
        threshold: float = 0.1
    ) -> List[Tuple[str, float, float]]:
        """
        Detect significant centrality changes.
        
        Args:
            previous: Previous centrality scores
            current: Current centrality scores
            threshold: Minimum change to report
            
        Returns:
            List of (country, previous_score, current_score)
        """
        changes = []
        
        all_countries = set(previous.keys()) | set(current.keys())
        
        for country in all_countries:
            prev = previous.get(country, 0)
            curr = current.get(country, 0)
            
            if abs(curr - prev) >= threshold:
                changes.append((country, prev, curr))
                
        return changes
    
    def get_key_players(self, top_n: int = 10) -> List[Dict]:
        """
        Get key players in the international system.
        
        Args:
            top_n: Number of top countries to return
            
        Returns:
            List of country dictionaries with scores
        """
        centrality = self.compute_centrality()
        betweenness = self.compute_betweenness()
        degree = self.compute_degree_centrality()
        
        # Combine metrics
        scores = {}
        all_countries = set(centrality.keys()) | set(betweenness.keys())
        
        for country in all_countries:
            score = (
                centrality.get(country, 0) * 0.5 +
                betweenness.get(country, 0) * 0.3 +
                degree.get(country, 0) * 0.2
            )
            scores[country] = {
                'country': country,
                'centrality': centrality.get(country, 0),
                'betweenness': betweenness.get(country, 0),
                'degree': degree.get(country, 0),
                'combined_score': score
            }
        
        # Sort by combined score
        sorted_scores = sorted(
            scores.values(), 
            key=lambda x: x['combined_score'], 
            reverse=True
        )
        
        return sorted_scores[:top_n]
    
    def get_tensions(self, threshold: float = -3.0) -> List[Dict]:
        """
        Get high-tension relationships (negative interactions).
        
        Args:
            threshold: Goldstein threshold for tension
            
        Returns:
            List of tension relationships
        """
        tensions = []
        
        for u, v, data in self.graph.edges(data=True):
            avg_goldstein = data.get('avg_goldstein', 0)
            
            if avg_goldstein < threshold:
                tensions.append({
                    'source': u,
                    'target': v,
                    'avg_goldstein': avg_goldstein,
                    'event_count': data.get('event_count', 0),
                    'event_types': data.get('event_types', [])
                })
        
        # Sort by severity
        tensions.sort(key=lambda x: x['avg_goldstein'])
        
        return tensions
    
    def get_coalitions(self) -> Dict[str, List[str]]:
        """
        Detect potential coalitions (clusters of positive relations).
        
        Returns:
            Dictionary of clusters
        """
        # Convert to undirected for clustering
        undirected = self.graph.to_undirected()
        
        if not undirected.edges():
            return {}
            
        # Find connected components
        components = list(nx.connected_components(undirected))
        
        # Filter to meaningful clusters (3+ nodes)
        coalitions = {}
        for i, comp in enumerate(components):
            if len(comp) >= 3:
                coalitions[f"coalition_{i}"] = list(comp)
                
        return coalitions
    
    def snapshot(self) -> nx.DiGraph:
        """
        Take a snapshot of current graph state.
        
        Returns:
            Copy of current graph
        """
        return self.graph.copy()
    
    def save_snapshot(self):
        """Save current graph to history."""
        snapshot = {
            'graph': self.snapshot(),
            'timestamp': datetime.now(),
            'centrality': self.compute_centrality()
        }
        self.history.append(snapshot)
        
    def compute_graph_stress(self) -> float:
        """
        Compute overall graph stress level.
        
        Returns:
            Stress score 0-100
        """
        if not self.graph.nodes():
            return 0.0
            
        # Factors contributing to stress:
        # 1. Number of conflict edges
        # 2. Average negativity
        # 3. Network fragmentation
        
        conflict_count = 0
        total_goldstein = 0
        edge_count = 0
        
        for u, v, data in self.graph.edges(data=True):
            edge_count += 1
            gs = data.get('avg_goldstein', 0)
            total_goldstein += gs
            
            if gs < -3:
                conflict_count += 1
        
        if edge_count == 0:
            return 0.0
            
        # Conflict ratio
        conflict_ratio = conflict_count / edge_count
        
        # Average negativity
        avg_negativity = min(abs(total_goldstein) / edge_count / 10, 1.0)
        
        # Fragmentation (inverse of connectivity)
        connected = nx.is_connected(self.graph.to_undirected())
        fragmentation = 0.5 if not connected else 0.1
        
        # Combined stress
        stress = (
            conflict_ratio * 40 +
            avg_negativity * 30 +
            fragmentation * 30
        )
        
        return min(stress, 100.0)
    
    def get_summary(self) -> Dict:
        """
        Get summary of current graph state.
        
        Returns:
            Summary dictionary
        """
        return {
            'num_countries': self.graph.number_of_nodes(),
            'num_relations': self.graph.number_of_edges(),
            'graph_stress': self.compute_graph_stress(),
            'key_players': self.get_key_players(5),
            'tensions': self.get_tensions()[:5]
        }


if __name__ == "__main__":
    # Test graph analyzer
    analyzer = GraphAnalyzer()
    
    # Add sample events
    events = [
        ('USA', 'CHN', 'Threaten', -3.0, 1.5),
        ('USA', 'CHN', 'Sanction', -4.0, 2.0),
        ('RUS', 'UKR', 'Conflict', -10.0, 3.0),
        ('GBR', 'FRA', 'Cooperate', 5.0, 1.0),
        ('DEU', 'FRA', 'Treaty', 6.0, 1.5),
        ('CHN', 'RUS', 'Cooperate', 4.0, 1.0),
        ('USA', 'GBR', 'Cooperate', 5.0, 1.0),
        ('IRN', 'SAU', 'Conflict', -8.0, 2.0),
    ]
    
    for actor1, actor2, event_type, goldstein, weight in events:
        analyzer.add_event(actor1, actor2, event_type, goldstein, weight)
    
    # Get summary
    summary = analyzer.get_summary()
    
    print("International Relations Graph Summary")
    print("=" * 50)
    print(f"Countries: {summary['num_countries']}")
    print(f"Relations: {summary['num_relations']}")
    print(f"Graph Stress: {summary['graph_stress']:.1f}/100")
    
    print("\nTop Key Players:")
    for player in summary['key_players']:
        print(f"  {player['country']}: {player['combined_score']:.3f}")
    
    print("\nTop Tensions:")
    for tension in summary['tensions']:
        print(f"  {tension['source']} ↔ {tension['target']}: {tension['avg_goldstein']:.1f}")
