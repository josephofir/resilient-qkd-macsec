#!/usr/bin/env python3
"""
QKD Key Management Entity (KME) Emulator
Generates quantum-derived Secure Association Keys at configurable rates via socket API
"""

import socket
import threading
import struct
import time
import secrets
import hashlib
from typing import Dict, Tuple


class QKD_KME:
    """Emulated QKD Key Management Entity"""

    def __init__(self, host='127.0.0.1', port=8888, key_generation_rate=100):
        """
        Initialize QKD KME emulator

        Args:
            host: Host address to bind to
            port: Port to listen on
            key_generation_rate: Keys generated per second
        """
        self.host = host
        self.port = port
        self.key_generation_rate = key_generation_rate
        self.running = False
        self.server_socket = None
        self.keys_generated = 0

    def generate_quantum_sak(self) -> bytes:
        """
        Generate a quantum-derived 128-bit (16 byte) SAK
        Uses cryptographically secure random number generator to simulate quantum randomness

        Returns:
            16-byte SAK
        """
        self.keys_generated += 1
        return secrets.token_bytes(16)  # 128-bit SAK

    def handle_client(self, client_socket: socket.socket, address: Tuple[str, int]):
        """Handle client requests for quantum SAKs"""
        print(f"[KME] Client connected from {address}")

        try:
            while self.running:
                # Receive request (4 bytes: request type)
                data = client_socket.recv(4)
                if not data:
                    break

                request_type = struct.unpack('!I', data)[0]

                if request_type == 1:  # SAK request
                    # Generate quantum SAK
                    sak = self.generate_quantum_sak()

                    # Send SAK (16 bytes)
                    client_socket.sendall(sak)

                elif request_type == 2:  # Statistics request
                    # Return keys generated count
                    stats = struct.pack('!I', self.keys_generated)
                    client_socket.sendall(stats)

        except Exception as e:
            print(f"[KME] Error handling client {address}: {e}")
        finally:
            client_socket.close()
            print(f"[KME] Client {address} disconnected")

    def start(self):
        """Start the KME server"""
        self.running = True
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)

        print(f"[KME] QKD KME started on {self.host}:{self.port}")
        print(f"[KME] Key generation rate: {self.key_generation_rate} keys/sec")

        while self.running:
            try:
                self.server_socket.settimeout(1.0)
                try:
                    client_socket, address = self.server_socket.accept()
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                except socket.timeout:
                    continue
            except Exception as e:
                if self.running:
                    print(f"[KME] Error: {e}")
                break

    def stop(self):
        """Stop the KME server"""
        print("[KME] Stopping QKD KME...")
        self.running = False
        if self.server_socket:
            self.server_socket.close()


class QKD_Client:
    """Client for communicating with QKD KME"""

    def __init__(self, host='127.0.0.1', port=8888):
        """Initialize QKD client"""
        self.host = host
        self.port = port
        self.socket = None

    def connect(self):
        """Connect to KME"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.connect((self.host, self.port))

    def request_sak(self) -> bytes:
        """Request a quantum-derived SAK from KME"""
        if not self.socket:
            self.connect()

        # Send SAK request
        request = struct.pack('!I', 1)
        self.socket.sendall(request)

        # Receive SAK (16 bytes)
        sak = self.socket.recv(16)
        return sak

    def get_statistics(self) -> int:
        """Get KME statistics"""
        if not self.socket:
            self.connect()

        # Send statistics request
        request = struct.pack('!I', 2)
        self.socket.sendall(request)

        # Receive statistics
        data = self.socket.recv(4)
        keys_generated = struct.unpack('!I', data)[0]
        return keys_generated

    def close(self):
        """Close connection"""
        if self.socket:
            self.socket.close()


if __name__ == '__main__':
    # Test the KME
    kme = QKD_KME()
    kme_thread = threading.Thread(target=kme.start)
    kme_thread.daemon = True
    kme_thread.start()

    time.sleep(1)

    # Test client
    client = QKD_Client()
    client.connect()

    print("\n[Test] Requesting 5 SAKs from KME:")
    for i in range(5):
        sak = client.request_sak()
        print(f"SAK {i+1}: {sak.hex()}")

    stats = client.get_statistics()
    print(f"\n[Test] Total keys generated: {stats}")

    client.close()
    kme.stop()
