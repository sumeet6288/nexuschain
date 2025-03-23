import hashlib
import json
import time
import logging
from datetime import datetime
from urllib.parse import urlparse
import requests

# Configure logging
logger = logging.getLogger(__name__)

class Transaction:
    def __init__(self, sender, document_id, document_hash, timestamp=None):
        self.sender = sender
        self.document_id = document_id
        self.document_hash = document_hash
        self.timestamp = timestamp or datetime.utcnow()
    
    def to_dict(self):
        return {
            'sender': self.sender,
            'document_id': self.document_id,
            'document_hash': self.document_hash,
            'timestamp': self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data):
        timestamp = datetime.fromisoformat(data['timestamp']) if isinstance(data['timestamp'], str) else data['timestamp']
        return cls(
            sender=data['sender'],
            document_id=data['document_id'],
            document_hash=data['document_hash'],
            timestamp=timestamp
        )

class Block:
    def __init__(self, index, transactions, proof, previous_hash, timestamp=None):
        self.index = index
        self.transactions = transactions
        self.proof = proof
        self.previous_hash = previous_hash
        self.timestamp = timestamp or time.time()
        self.hash = self.calculate_hash()
    
    def calculate_hash(self):
        block_string = json.dumps({
            'index': self.index,
            'transactions': [tx.to_dict() for tx in self.transactions],
            'proof': self.proof,
            'previous_hash': self.previous_hash,
            'timestamp': self.timestamp
        }, sort_keys=True).encode()
        
        return hashlib.sha256(block_string).hexdigest()
    
    def to_dict(self):
        return {
            'index': self.index,
            'transactions': [tx.to_dict() for tx in self.transactions],
            'proof': self.proof,
            'previous_hash': self.previous_hash,
            'timestamp': self.timestamp,
            'hash': self.hash
        }
    
    @classmethod
    def from_dict(cls, data):
        transactions = [Transaction.from_dict(tx) for tx in data['transactions']]
        block = cls(
            index=data['index'],
            transactions=transactions,
            proof=data['proof'],
            previous_hash=data['previous_hash'],
            timestamp=data['timestamp']
        )
        return block

class Blockchain:
    def __init__(self):
        self.chain = []
        self.pending_transactions = []
        self.nodes = set()
        self.difficulty = 4  # Number of leading zeros required for proof of work
    
    def create_genesis_block(self):
        # Create the first block with no previous hash
        genesis_block = Block(0, [], 100, "0")
        self.chain.append(genesis_block)
        return genesis_block
    
    def get_last_block(self):
        return self.chain[-1] if self.chain else None
    
    def add_transaction(self, transaction):
        self.pending_transactions.append(transaction)
        return self.get_last_block().index + 1 if self.chain else 0
    
    def proof_of_work(self, last_proof):
        """
        Simple Proof of Work Algorithm:
         - Find a number p' such that hash(pp') contains leading 4 zeroes, where p is the previous p'
         - p is the previous proof, and p' is the new proof
        """
        proof = 0
        while not self.valid_proof(last_proof, proof):
            proof += 1
        
        return proof
    
    def valid_proof(self, last_proof, proof):
        guess = f'{last_proof}{proof}'.encode()
        guess_hash = hashlib.sha256(guess).hexdigest()
        return guess_hash[:self.difficulty] == '0' * self.difficulty
    
    def mine_block(self, miner_address):
        """
        Creates a new Block and adds it to the chain after validation
        """
        logger.info(f"Starting to mine a new block with miner address: {miner_address}")
        try:
            if not self.chain:
                logger.info("No existing blockchain found. Creating genesis block.")
                self.create_genesis_block()
            
            last_block = self.get_last_block()
            last_proof = last_block.proof
            logger.info(f"Starting proof of work. Last proof: {last_proof}")
            
            proof = self.proof_of_work(last_proof)
            logger.info(f"Proof of work completed. New proof: {proof}")
            
            # Reward the miner by adding a transaction
            reward_transaction = Transaction(
                sender="0",  # 0 indicates a mining reward
                document_id=None,
                document_hash=None,
                timestamp=datetime.utcnow()
            )
            
            # Add reward transaction to pending transactions
            self.pending_transactions.append(reward_transaction)
            logger.info(f"Mining reward transaction added. Total pending transactions: {len(self.pending_transactions)}")
            
            # Create a new block
            block = Block(
                index=last_block.index + 1,
                transactions=self.pending_transactions,
                proof=proof,
                previous_hash=last_block.hash
            )
            
            # Reset the current list of pending transactions
            self.pending_transactions = []
            
            # Add the new block to the chain
            self.chain.append(block)
            logger.info(f"New block added to chain. Chain length: {len(self.chain)}, Block index: {block.index}, Hash: {block.hash[:10]}...")
            
            return block
        except Exception as e:
            logger.error(f"Error mining block: {str(e)}")
            raise
    
    def register_node(self, address):
        """
        Add a new node to the list of nodes
        """
        parsed_url = urlparse(address)
        self.nodes.add(parsed_url.netloc)
    
    def valid_chain(self, chain):
        """
        Determine if a given blockchain is valid
        """
        last_block = chain[0]
        current_index = 1
        
        while current_index < len(chain):
            block = chain[current_index]
            
            # Check that the hash of the block is correct
            if block.previous_hash != last_block.hash:
                return False
            
            # Check that the Proof of Work is correct
            if not self.valid_proof(last_block.proof, block.proof):
                return False
            
            last_block = block
            current_index += 1
        
        return True
    
    def resolve_conflicts(self):
        """
        Consensus algorithm: resolves conflicts by replacing our chain
        with the longest valid chain in the network
        """
        logger.info("Starting consensus process to resolve conflicts...")
        try:
            neighbours = self.nodes
            new_chain = None
            
            # Find the chains longer than ours
            max_length = len(self.chain)
            logger.info(f"Current chain length: {max_length}, Number of peers: {len(neighbours)}")
            
            # Grab and verify the chains from all the nodes in our network
            for node in neighbours:
                logger.info(f"Requesting chain from node: {node}")
                try:
                    response = requests.get(f'http://{node}/api/chain')
                    
                    if response.status_code == 200:
                        chain_data = response.json()
                        if 'length' in chain_data and 'chain' in chain_data:
                            length = chain_data['length']
                            chain = chain_data['chain']
                            logger.info(f"Received chain from {node}, length: {length}")
                            
                            # Convert the chain data back to Block objects
                            reconstructed_chain = [Block.from_dict(block_data) for block_data in chain]
                            
                            # Check if the length is longer and the chain is valid
                            is_valid = self.valid_chain(reconstructed_chain)
                            logger.info(f"Chain from {node} is valid: {is_valid}")
                            
                            if length > max_length and is_valid:
                                max_length = length
                                new_chain = reconstructed_chain
                                logger.info(f"Found longer valid chain from {node}, length: {length}")
                        else:
                            logger.warning(f"Invalid response format from node {node}")
                    else:
                        logger.warning(f"Failed to get chain from {node}, status code: {response.status_code}")
                except Exception as e:
                    logger.error(f"Error connecting to node {node}: {str(e)}")
            
            # Replace our chain if we discovered a new, valid, longer chain
            if new_chain:
                logger.info(f"Replacing chain with new chain of length {len(new_chain)}")
                self.chain = new_chain
                return True
            else:
                logger.info("No valid longer chain found, keeping current chain")
                return False
        except Exception as e:
            logger.error(f"Error in resolve_conflicts: {str(e)}")
            return False
