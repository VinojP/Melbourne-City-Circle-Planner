"""Walking routes on the OpenStreetMap footpath network around the City Circle.

The walking network is downloaded once from OpenStreetMap (via OSMnx) and
cached as GraphML, like the other datasets. Routes and distances are then
worked out locally with Dijkstra's algorithm, so no routing service is needed.
"""
import os

import networkx as nx
import numpy as np
import osmnx as ox

from data_loader import CACHE_DIR

GRAPH_PATH = os.path.join(CACHE_DIR, "walk_graph.graphml")
BUFFER_DEG = 0.01  # about 1 km around the outermost tram stops
WALK_SPEED_M_PER_MIN = 80


def walk_minutes(dist_m):
    """Walking time in whole minutes, at least 1."""
    return np.maximum(np.round(np.asarray(dist_m, dtype=float) / WALK_SPEED_M_PER_MIN), 1)


class WalkNetwork:
    def __init__(self, graph):
        self.graph = graph
        self.node_ids = np.array(list(graph.nodes))
        self.node_lat = np.array([graph.nodes[n]["y"] for n in self.node_ids], dtype=float)
        self.node_lon = np.array([graph.nodes[n]["x"] for n in self.node_ids], dtype=float)

    def nearest_node(self, lat, lon):
        """The network node closest to a point, and the straight-line metres to reach it.

        Equirectangular distance is accurate enough at city scale.
        """
        dy = (self.node_lat - lat) * 111_000
        dx = (self.node_lon - lon) * 111_000 * np.cos(np.radians(lat))
        d2 = dx * dx + dy * dy
        i = np.argmin(d2)
        return self.node_ids[i], float(np.sqrt(d2[i]))

    def distances_to_points(self, lat, lon, points_lat, points_lon, cutoff_m):
        """Walking distance in metres from one point to many, NaN where none is found within cutoff_m.

        Runs Dijkstra once from the start, so a whole list of places costs one search.
        """
        start, start_m = self.nearest_node(lat, lon)
        reach = nx.single_source_dijkstra_path_length(self.graph, start, cutoff=cutoff_m, weight="length")
        out = []
        for plat, plon in zip(points_lat, points_lon):
            end, end_m = self.nearest_node(plat, plon)
            out.append(start_m + reach[end] + end_m if end in reach else np.nan)
        return np.array(out, dtype=float)

    def route(self, from_lat, from_lon, to_lat, to_lon):
        """Shortest walking path as a list of [lat, lon] points, and its length in metres.

        Raises networkx.NetworkXNoPath if the two points are not connected.
        """
        start, start_m = self.nearest_node(from_lat, from_lon)
        end, end_m = self.nearest_node(to_lat, to_lon)
        nodes = nx.shortest_path(self.graph, start, end, weight="length")
        node = self.graph.nodes
        path = [[from_lat, from_lon], [node[nodes[0]]["y"], node[nodes[0]]["x"]]]
        # Include the short walks from the stop onto the network and off it to the place.
        length = start_m + end_m
        for u, v in zip(nodes, nodes[1:]):
            edge = min(self.graph.get_edge_data(u, v).values(), key=lambda d: d["length"])
            length += edge["length"]
            if "geometry" in edge:
                # Curved street: follow its shape, oriented from u to v.
                coords = [[y, x] for x, y in edge["geometry"].coords]
                if np.hypot(coords[0][0] - node[u]["y"], coords[0][1] - node[u]["x"]) > np.hypot(
                    coords[-1][0] - node[u]["y"], coords[-1][1] - node[u]["x"]
                ):
                    coords.reverse()
                path.extend(coords[1:])
            else:
                path.append([node[v]["y"], node[v]["x"]])
        path.append([to_lat, to_lon])
        return path, length


def load_walk_network(stops):
    """Load the cached walking network, downloading it from OpenStreetMap the first time."""
    if os.path.exists(GRAPH_PATH):
        graph = ox.load_graphml(GRAPH_PATH)
    else:
        bbox = (
            float(stops["lon"].min()) - BUFFER_DEG,  # left
            float(stops["lat"].min()) - BUFFER_DEG,  # bottom
            float(stops["lon"].max()) + BUFFER_DEG,  # right
            float(stops["lat"].max()) + BUFFER_DEG,  # top
        )
        graph = ox.graph_from_bbox(bbox, network_type="walk")
        os.makedirs(CACHE_DIR, exist_ok=True)
        ox.save_graphml(graph, GRAPH_PATH)
    return WalkNetwork(graph)
