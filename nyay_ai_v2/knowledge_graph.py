"""
knowledge_graph.py — Legal Knowledge Graph for Nyay AI v2
Features:
  - Build entity-relation graph from ingested chunks
  - D3.js-compatible JSON export
  - Graph-augmented retrieval context
  - Entity-centric search
"""

import networkx as nx
from collections import defaultdict
from itertools import combinations
from typing import List, Dict, Optional


class LegalKnowledgeGraph:
    """Build and query a legal knowledge graph using NetworkX."""

    def __init__(self):
        self.G = nx.DiGraph()
        self._entity_chunks = defaultdict(list)  # entity → [chunk_ids]

    def build_from_chunks(self, chunks: List[Dict]):
        """Build knowledge graph from ingested chunks."""
        self.G.clear()
        self._entity_chunks.clear()

        for chunk in chunks:
            chunk_id = chunk.get("chunk_id", 0)
            entities = chunk.get("entities", [])

            for ent in entities:
                ent_key = ent["text"].strip()
                ent_type = ent["type"]

                if not self.G.has_node(ent_key):
                    self.G.add_node(ent_key, type=ent_type, mentions=0)
                self.G.nodes[ent_key]["mentions"] += 1
                self._entity_chunks[ent_key].append(chunk_id)

            # Add edges between co-occurring entities in the same chunk
            unique_ents = list({e["text"].strip(): e for e in entities}.values())
            for e1, e2 in combinations(unique_ents, 2):
                k1, k2 = e1["text"].strip(), e2["text"].strip()
                t1, t2 = e1["type"], e2["type"]

                # Determine relation type
                relation = self._infer_relation(t1, t2)

                if self.G.has_edge(k1, k2):
                    self.G[k1][k2]["weight"] += 1
                else:
                    self.G.add_edge(k1, k2, relation=relation, weight=1)

    def _infer_relation(self, type1: str, type2: str) -> str:
        """Infer relation type from entity types."""
        pair = frozenset([type1, type2])

        if pair == frozenset(["SECTION", "ACT"]):
            return "part_of"
        elif pair == frozenset(["ARTICLE", "ACT"]):
            return "defined_in"
        elif pair == frozenset(["CASE", "COURT"]):
            return "decided_by"
        elif pair == frozenset(["CASE", "SECTION"]):
            return "interprets"
        elif pair == frozenset(["CASE", "ARTICLE"]):
            return "invokes"
        elif pair == frozenset(["SECTION", "SECTION"]):
            return "related_to"
        elif pair == frozenset(["ARTICLE", "ARTICLE"]):
            return "related_to"
        elif "COURT" in pair:
            return "jurisdiction"
        else:
            return "co_occurs"

    def get_d3_data(self, max_nodes: int = 150) -> Dict:
        """Export graph as D3.js-compatible JSON."""
        if not self.G.nodes:
            return {"nodes": [], "links": []}

        # Get top nodes by mention count
        nodes_sorted = sorted(
            self.G.nodes(data=True),
            key=lambda x: x[1].get("mentions", 0),
            reverse=True
        )[:max_nodes]
        node_ids = {n[0] for n in nodes_sorted}

        # Color map
        type_colors = {
            "SECTION": "#00d4ff",     # Cyan
            "ARTICLE": "#00ff88",     # Green
            "ACT": "#ff9f43",         # Amber
            "COURT": "#a855f7",       # Purple
            "CASE": "#ff6b9d",        # Pink
            "ABBREVIATION": "#ffd700", # Gold
        }

        nodes = []
        for node_id, data in nodes_sorted:
            nodes.append({
                "id": node_id,
                "type": data.get("type", "UNKNOWN"),
                "mentions": data.get("mentions", 1),
                "color": type_colors.get(data.get("type", ""), "#888888"),
                "size": min(8 + data.get("mentions", 1) * 2, 30),
            })

        links = []
        for u, v, data in self.G.edges(data=True):
            if u in node_ids and v in node_ids:
                links.append({
                    "source": u,
                    "target": v,
                    "relation": data.get("relation", "co_occurs"),
                    "weight": data.get("weight", 1),
                })

        return {"nodes": nodes, "links": links}

    def get_entity_context(self, entity_name: str) -> Dict:
        """Get context for a specific entity."""
        if entity_name not in self.G:
            return {"found": False}

        node_data = self.G.nodes[entity_name]
        neighbors = []

        for neighbor in self.G.neighbors(entity_name):
            edge_data = self.G[entity_name][neighbor]
            neighbors.append({
                "entity": neighbor,
                "type": self.G.nodes[neighbor].get("type", "UNKNOWN"),
                "relation": edge_data.get("relation", "co_occurs"),
                "weight": edge_data.get("weight", 1),
            })

        # Also check incoming edges
        for predecessor in self.G.predecessors(entity_name):
            edge_data = self.G[predecessor][entity_name]
            neighbors.append({
                "entity": predecessor,
                "type": self.G.nodes[predecessor].get("type", "UNKNOWN"),
                "relation": edge_data.get("relation", "co_occurs"),
                "weight": edge_data.get("weight", 1),
            })

        # Deduplicate
        seen = set()
        unique_neighbors = []
        for n in neighbors:
            if n["entity"] not in seen:
                seen.add(n["entity"])
                unique_neighbors.append(n)

        return {
            "found": True,
            "entity": entity_name,
            "type": node_data.get("type", "UNKNOWN"),
            "mentions": node_data.get("mentions", 0),
            "connected_entities": unique_neighbors,
            "chunk_ids": self._entity_chunks.get(entity_name, []),
        }

    def search_entities(self, query: str) -> List[Dict]:
        """Search for entities matching query."""
        query_lower = query.lower()
        results = []
        for node, data in self.G.nodes(data=True):
            if query_lower in node.lower():
                results.append({
                    "entity": node,
                    "type": data.get("type", "UNKNOWN"),
                    "mentions": data.get("mentions", 0),
                    "connections": self.G.degree(node),
                })
        return sorted(results, key=lambda x: x["mentions"], reverse=True)[:20]

    def get_stats(self) -> Dict:
        """Get graph statistics."""
        if not self.G.nodes:
            return {"nodes": 0, "edges": 0, "components": 0, "types": {}}

        type_counts = defaultdict(int)
        for _, data in self.G.nodes(data=True):
            type_counts[data.get("type", "UNKNOWN")] += 1

        return {
            "nodes": self.G.number_of_nodes(),
            "edges": self.G.number_of_edges(),
            "types": dict(type_counts),
            "density": round(nx.density(self.G), 4),
        }
