import os
import sqlite3
import matplotlib.pyplot as plt
import networkx as nx

from  pathlib import Path



from dotenv import load_dotenv
load_dotenv()


from discovery import DiscoveryAgent

agent = DiscoveryAgent()
G = agent.discover()

def test_connection():
    """
    Test connection of database
    """

    try: 
        db_path = os.getenv("DATABASE")
        conn = sqlite3.connect(db_path)
        
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM tracks")
        track_count = cursor.fetchone()[0]
        
        conn.close()
        print(f"Database connection successful. Found {track_count} tracks.")
        return True

    except Exception as e:
        # Notify users there was an error
        print(f"Database connection failed: {e}")
        return False


"""
visualize
"""
def plot_graph(G, title ="Graph visualization"):
    """
    Plot a NetworkX graph with speific table of color and fields
    """
    labels = {}
    for node in G.nodes():
        if 'tableName' in G.nodes[node]:  # Label nodes with table names
            labels[node] = G.nodes[node]['tableName']
        elif 'columnName' in G.nodes[node]:  # Label nodes with column names
            labels[node] = G.nodes[node]['columnName']
        else:
            labels[node] = str(node)  # Default to the node ID as label

    color_map = []
    for node in G.nodes():
        if 'tableName' in G.nodes[node]:  # Tables are red
            color_map.append('red')
        elif 'columnName' in G.nodes[node]:  # Columns are green
            color_map.append('green')
        else:  # Other nodes are blue
            color_map.append('blue')

    # Define graph layout using Graphviz's 'neato' algorithm
    pos = nx.nx_agraph.graphviz_layout(G, prog='neato')
    plt.rcParams['figure.figsize'] = [20, 20]  # Set figure size
    nx.draw(G, pos, labels=labels, node_color=color_map, with_labels=True)  # Draw the graph with labels and colors
    plt.title(title)  # Add a title to the plot
    plt.show()


    
if __name__ =="__main__":
    # test_connection()
    plot_graph(G)