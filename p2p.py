import requests
import json
import logging
from urllib.parse import urlparse

# Configure logging
logger = logging.getLogger(__name__)

# List of known peers (will be populated at runtime)
peers = set()

def register_peer(peer_address):
    """
    Add a new peer to the network
    """
    parsed_url = urlparse(peer_address)
    peers.add(parsed_url.netloc)
    logger.debug(f"Registered new peer: {parsed_url.netloc}")
    return True

def get_peers():
    """
    Get the list of all known peers
    """
    return list(peers)

def broadcast_new_block(block):
    """
    Broadcast a newly mined block to all peers
    """
    block_data = block.to_dict()
    headers = {'Content-Type': 'application/json'}
    
    # Send the new block to all known peers
    successful_broadcasts = 0
    for peer in peers:
        try:
            response = requests.post(f'http://{peer}/api/block/new', 
                                    data=json.dumps(block_data),
                                    headers=headers)
            if response.status_code == 200:
                successful_broadcasts += 1
                logger.debug(f"Successfully broadcast block to peer: {peer}")
            else:
                logger.warning(f"Failed to broadcast block to peer: {peer} - Status: {response.status_code}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error broadcasting to peer {peer}: {e}")
    
    logger.info(f"Broadcast block to {successful_broadcasts}/{len(peers)} peers")
    return successful_broadcasts

def broadcast_new_transaction(transaction):
    """
    Broadcast a new transaction to all peers
    """
    transaction_data = transaction.to_dict()
    headers = {'Content-Type': 'application/json'}
    
    # Send the new transaction to all known peers
    successful_broadcasts = 0
    for peer in peers:
        try:
            response = requests.post(f'http://{peer}/api/transaction/new', 
                                    data=json.dumps(transaction_data),
                                    headers=headers)
            if response.status_code == 201:
                successful_broadcasts += 1
                logger.debug(f"Successfully broadcast transaction to peer: {peer}")
            else:
                logger.warning(f"Failed to broadcast transaction to peer: {peer} - Status: {response.status_code}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error broadcasting to peer {peer}: {e}")
    
    logger.info(f"Broadcast transaction to {successful_broadcasts}/{len(peers)} peers")
    return successful_broadcasts

def register_with_peers(node_address):
    """
    Register this node with all known peers
    """
    data = {
        'nodes': [node_address]
    }
    headers = {'Content-Type': 'application/json'}
    
    successful_registrations = 0
    for peer in peers:
        try:
            response = requests.post(f'http://{peer}/api/nodes/register', 
                                    data=json.dumps(data),
                                    headers=headers)
            if response.status_code == 201:
                successful_registrations += 1
                logger.debug(f"Successfully registered with peer: {peer}")
            else:
                logger.warning(f"Failed to register with peer: {peer} - Status: {response.status_code}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error registering with peer {peer}: {e}")
    
    logger.info(f"Registered with {successful_registrations}/{len(peers)} peers")
    return successful_registrations

def fetch_peers_from_seed(seed_node):
    """
    Fetch a list of peers from a seed node
    """
    try:
        response = requests.get(f'http://{seed_node}/api/nodes/list')
        if response.status_code == 200:
            new_peers = response.json().get('nodes', [])
            for peer in new_peers:
                register_peer(peer)
            logger.info(f"Fetched {len(new_peers)} peers from seed node {seed_node}")
            return True
        else:
            logger.warning(f"Failed to fetch peers from seed node: {seed_node} - Status: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching peers from seed node {seed_node}: {e}")
        return False
