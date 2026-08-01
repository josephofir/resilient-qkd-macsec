#!/usr/bin/env python3
"""
MACsec Key Agreement (MKA) Protocol Implementation
Implements MKPDU structures with optional QKD_Key_Id TLV
"""

import struct
import time
import hashlib
import hmac
from dataclasses import dataclass
from typing import Optional, List
from enum import IntEnum


class ParameterSetType(IntEnum):
    """MKA Parameter Set Types"""
    BASIC = 1
    LIVE_PEER = 2
    POTENTIAL_PEER = 3
    DISTRIBUTED_SAK = 4
    QKD_KEY_ID = 255  # Custom TLV for QKD Key Identifier


@dataclass
class QKD_Key_Id:
    """
    24-octet QKD Key Identifier TLV
    - 8 octets: timestamp (when quantum SAK was generated)
    - 12 octets: unique identifier (binds SAK to QKD session)
    - 4 octets: integrity field (HMAC truncated)
    """
    timestamp: int  # 8 bytes - Unix timestamp in microseconds
    unique_id: bytes  # 12 bytes - Unique session/key block identifier
    integrity: bytes  # 4 bytes - Truncated HMAC-SHA256

    def to_bytes(self) -> bytes:
        """Serialize QKD_Key_Id to bytes"""
        data = struct.pack('!Q', self.timestamp)  # 8 bytes
        data += self.unique_id  # 12 bytes
        data += self.integrity  # 4 bytes
        return data

    @classmethod
    def from_bytes(cls, data: bytes):
        """Deserialize QKD_Key_Id from bytes"""
        if len(data) != 24:
            raise ValueError(f"QKD_Key_Id must be 24 bytes, got {len(data)}")

        timestamp = struct.unpack('!Q', data[0:8])[0]
        unique_id = data[8:20]
        integrity = data[20:24]

        return cls(timestamp=timestamp, unique_id=unique_id, integrity=integrity)

    @classmethod
    def generate(cls, kek: bytes):
        """
        Generate a new QKD_Key_Id

        Args:
            kek: Key Encryption Key for computing integrity field
        """
        import secrets

        timestamp = int(time.time() * 1_000_000)  # Microseconds
        unique_id = secrets.token_bytes(12)

        # Compute integrity field (truncated HMAC-SHA256)
        data_to_mac = struct.pack('!Q', timestamp) + unique_id
        full_mac = hmac.new(kek, data_to_mac, hashlib.sha256).digest()
        integrity = full_mac[:4]  # Truncate to 4 bytes

        return cls(timestamp=timestamp, unique_id=unique_id, integrity=integrity)

    def verify(self, kek: bytes) -> bool:
        """Verify integrity field"""
        data_to_mac = struct.pack('!Q', self.timestamp) + self.unique_id
        expected_mac = hmac.new(kek, data_to_mac, hashlib.sha256).digest()[:4]
        return hmac.compare_digest(self.integrity, expected_mac)


@dataclass
class ParameterSet:
    """Generic MKA Parameter Set (Type-Length-Value)"""
    type: int
    length: int
    value: bytes

    def to_bytes(self) -> bytes:
        """Serialize parameter set"""
        # TLV format: Type (1 byte), Length (1 byte), Value (variable)
        # Length includes the entire parameter set (type + length + value)
        total_length = 2 + len(self.value)

        # Pad to multiple of 4 octets as per IEEE 802.1X
        padding = (4 - (total_length % 4)) % 4
        padded_value = self.value + b'\x00' * padding

        header = struct.pack('!BB', self.type, total_length + padding)
        return header + padded_value

    @classmethod
    def from_bytes(cls, data: bytes):
        """Deserialize parameter set"""
        if len(data) < 2:
            raise ValueError("Parameter set too short")

        param_type, length = struct.unpack('!BB', data[0:2])

        # Extract value (length includes type + length bytes + value + padding)
        # So actual data is from byte 2 to byte length
        value_with_padding = data[2:length]

        # Note: value may include padding zeros
        # Individual parameter handlers must handle their expected sizes
        return cls(type=param_type, length=length, value=value_with_padding)


class MKPDU:
    """MACsec Key Agreement Protocol Data Unit"""

    def __init__(self):
        self.version = 3  # MKA version
        self.parameter_sets: List[ParameterSet] = []

    def add_basic_parameter_set(self, member_id: bytes, message_number: int):
        """Add Basic Parameter Set (required)"""
        # Simplified Basic Parameter Set
        value = member_id[:12]  # Member Identifier (12 bytes)
        value += struct.pack('!I', message_number)  # Message Number (4 bytes)

        param = ParameterSet(
            type=ParameterSetType.BASIC,
            length=0,  # Will be calculated in to_bytes
            value=value
        )
        self.parameter_sets.append(param)

    def add_live_peer_list(self, peer_ids: List[bytes]):
        """Add Live Peer List Parameter Set"""
        value = b''.join(peer_ids)

        param = ParameterSet(
            type=ParameterSetType.LIVE_PEER,
            length=0,
            value=value
        )
        self.parameter_sets.append(param)

    def add_distributed_sak(self, sak: bytes, key_number: int,
                            qkd_key_id: Optional[QKD_Key_Id] = None):
        """
        Add Distributed SAK Parameter Set

        Args:
            sak: 16-byte Secure Association Key (encrypted)
            key_number: Key number
            qkd_key_id: Optional QKD Key Identifier
        """
        # Distributed SAK format (simplified)
        # Key Number (4 bytes) + Encrypted SAK (16 bytes)
        value = struct.pack('!I', key_number)
        value += sak

        param = ParameterSet(
            type=ParameterSetType.DISTRIBUTED_SAK,
            length=0,
            value=value
        )
        self.parameter_sets.append(param)

        # Add QKD_Key_Id TLV if provided
        if qkd_key_id:
            qkd_param = ParameterSet(
                type=ParameterSetType.QKD_KEY_ID,
                length=0,
                value=qkd_key_id.to_bytes()
            )
            self.parameter_sets.append(qkd_param)

    def to_bytes(self) -> bytes:
        """Serialize MKPDU to bytes"""
        # MKA PDU Header (simplified)
        # Version (1 byte) + Reserved (3 bytes)
        data = struct.pack('!B3x', self.version)

        # Add all parameter sets
        for param in self.parameter_sets:
            data += param.to_bytes()

        return data

    def get_size(self) -> int:
        """Get MKPDU size in bytes"""
        return len(self.to_bytes())

    @classmethod
    def from_bytes(cls, data: bytes):
        """Deserialize MKPDU from bytes"""
        mkpdu = cls()

        if len(data) < 4:
            raise ValueError("MKPDU too short")

        # Parse header
        mkpdu.version = data[0]

        # Parse parameter sets
        offset = 4
        while offset < len(data):
            if offset + 2 > len(data):
                break

            param_type, param_length = struct.unpack('!BB', data[offset:offset+2])

            if param_length == 0:
                break

            if offset + param_length > len(data):
                break

            param_data = data[offset:offset+param_length]
            param = ParameterSet.from_bytes(param_data)
            mkpdu.parameter_sets.append(param)

            offset += param_length

        return mkpdu

    def has_qkd_key_id(self) -> bool:
        """Check if MKPDU contains QKD Key ID"""
        return any(p.type == ParameterSetType.QKD_KEY_ID for p in self.parameter_sets)

    def get_qkd_key_id(self) -> Optional[QKD_Key_Id]:
        """Extract QKD Key ID if present"""
        for param in self.parameter_sets:
            if param.type == ParameterSetType.QKD_KEY_ID:
                # Extract only the first 24 bytes (actual QKD_Key_Id, excluding padding)
                return QKD_Key_Id.from_bytes(param.value[:24])
        return None


class MKA_Session:
    """MKA Session Manager"""

    def __init__(self, member_id: bytes, kek: bytes):
        """
        Initialize MKA session

        Args:
            member_id: 12-byte member identifier
            kek: Key Encryption Key for encrypting SAKs
        """
        self.member_id = member_id
        self.kek = kek
        self.message_number = 0
        self.key_number = 1

    def create_baseline_mkpdu(self, peer_ids: List[bytes]) -> MKPDU:
        """
        Create baseline MKPDU (without QKD)

        Args:
            peer_ids: List of peer member IDs
        """
        mkpdu = MKPDU()

        # Add Basic Parameter Set
        mkpdu.add_basic_parameter_set(self.member_id, self.message_number)

        # Add Live Peer List
        mkpdu.add_live_peer_list(peer_ids)

        # Add Distributed SAK (with dummy encrypted SAK)
        dummy_sak = b'\x00' * 16  # Placeholder encrypted SAK
        mkpdu.add_distributed_sak(dummy_sak, self.key_number)

        self.message_number += 1
        return mkpdu

    def create_qkd_mkpdu(self, peer_ids: List[bytes], sak: bytes) -> MKPDU:
        """
        Create QKD-enhanced MKPDU (with QKD_Key_Id TLV)

        Args:
            peer_ids: List of peer member IDs
            sak: Quantum-derived SAK from KME
        """
        mkpdu = MKPDU()

        # Add Basic Parameter Set
        mkpdu.add_basic_parameter_set(self.member_id, self.message_number)

        # Add Live Peer List
        mkpdu.add_live_peer_list(peer_ids)

        # Generate QKD Key Identifier
        qkd_key_id = QKD_Key_Id.generate(self.kek)

        # Add Distributed SAK with QKD Key ID
        mkpdu.add_distributed_sak(sak, self.key_number, qkd_key_id)

        self.message_number += 1
        return mkpdu


if __name__ == '__main__':
    # Test MKPDU creation
    import secrets

    member_id = secrets.token_bytes(12)
    kek = secrets.token_bytes(16)
    session = MKA_Session(member_id, kek)

    # Create baseline MKPDU
    peer_ids = [secrets.token_bytes(12), secrets.token_bytes(12)]
    baseline_mkpdu = session.create_baseline_mkpdu(peer_ids)

    print(f"Baseline MKPDU size: {baseline_mkpdu.get_size()} bytes")
    print(f"Has QKD Key ID: {baseline_mkpdu.has_qkd_key_id()}")

    # Create QKD MKPDU
    quantum_sak = secrets.token_bytes(16)
    qkd_mkpdu = session.create_qkd_mkpdu(peer_ids, quantum_sak)

    print(f"\nQKD MKPDU size: {qkd_mkpdu.get_size()} bytes")
    print(f"Has QKD Key ID: {qkd_mkpdu.has_qkd_key_id()}")
    print(f"Size increase: {qkd_mkpdu.get_size() - baseline_mkpdu.get_size()} bytes")

    # Test serialization/deserialization
    serialized = qkd_mkpdu.to_bytes()
    deserialized = MKPDU.from_bytes(serialized)

    qkd_id = deserialized.get_qkd_key_id()
    if qkd_id:
        print(f"\nQKD Key ID timestamp: {qkd_id.timestamp}")
        print(f"QKD Key ID unique_id: {qkd_id.unique_id.hex()}")
        print(f"QKD Key ID integrity verified: {qkd_id.verify(kek)}")
