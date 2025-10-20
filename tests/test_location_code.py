import pytest
import pytest
from app.encoding import encode, decode, validate, LocationCodeError


class TestLocationEncoding:
    """Test location code encoding/decoding functions"""
    
    def test_encode_valid_inputs(self):
        """Test encoding with valid inputs"""
        assert encode(1, 1, 1) == "C01-D01-B01"
        assert encode(12, 34, 56) == "C12-D34-B56"
        assert encode(99, 99, 99) == "C99-D99-B99"
    
    def test_encode_invalid_inputs(self):
        """Test encoding with invalid inputs"""
        with pytest.raises(LocationCodeError):
            encode(0, 1, 1)  # Cabinet 0
        
        with pytest.raises(LocationCodeError):
            encode(1, 0, 1)  # Drawer 0
        
        with pytest.raises(LocationCodeError):
            encode(1, 1, 0)  # Box 0
        
        with pytest.raises(LocationCodeError):
            encode(100, 1, 1)  # Cabinet > 99
        
        with pytest.raises(LocationCodeError):
            encode(1, 100, 1)  # Drawer > 99
        
        with pytest.raises(LocationCodeError):
            encode(1, 1, 100)  # Box > 99
    
    def test_decode_valid_codes(self):
        """Test decoding with valid location codes"""
        assert decode("C01-D01-B01") == (1, 1, 1)
        assert decode("C12-D34-B56") == (12, 34, 56)
        assert decode("C99-D99-B99") == (99, 99, 99)
    
    def test_decode_invalid_codes(self):
        """Test decoding with invalid location codes"""
        with pytest.raises(LocationCodeError):
            decode("C00-D01-B01")  # Cabinet 00
        
        with pytest.raises(LocationCodeError):
            decode("C01-D00-B01")  # Drawer 00
        
        with pytest.raises(LocationCodeError):
            decode("C01-D01-B00")  # Box 00
        
        with pytest.raises(LocationCodeError):
            decode("X01-D01-B01")  # Invalid prefix
        
        with pytest.raises(LocationCodeError):
            decode("C1-D01-B01")   # Missing zero padding
        
        with pytest.raises(LocationCodeError):
            decode("C01-D01")      # Missing box part
    
    def test_validate_valid_codes(self):
        """Test validation with valid codes"""
        assert validate("C01-D01-B01") is True
        assert validate("C12-D34-B56") is True
        assert validate("C99-D99-B99") is True
    
    def test_validate_invalid_codes(self):
        """Test validation with invalid codes"""
        assert validate("C00-D01-B01") is False  # Cabinet 00
        assert validate("C01-D00-B01") is False  # Drawer 00
        assert validate("C01-D01-B00") is False  # Box 00
        assert validate("X01-D01-B01") is False  # Invalid prefix
        assert validate("C1-D01-B01") is False   # Missing padding
        assert validate("C01-D01") is False      # Incomplete
        assert validate("") is False             # Empty string
        assert validate(None) is False           # None input
        assert validate(123) is False            # Non-string input
    
    def test_encode_decode_roundtrip(self):
        """Test that encode/decode are inverse operations"""
        test_cases = [
            (1, 1, 1),
            (5, 10, 15),
            (99, 99, 99),
            (1, 99, 1),
        ]
        
        for cabinet, drawer, box in test_cases:
            code = encode(cabinet, drawer, box)
            decoded = decode(code)
            assert decoded == (cabinet, drawer, box)
    
    def test_boundary_values(self):
        """Test boundary values (1 and 99)"""
        # Test minimum values
        code_min = encode(1, 1, 1)
        assert code_min == "C01-D01-B01"
        assert decode(code_min) == (1, 1, 1)
        assert validate(code_min) is True
        
        # Test maximum values
        code_max = encode(99, 99, 99)
        assert code_max == "C99-D99-B99"
        assert decode(code_max) == (99, 99, 99)
        assert validate(code_max) is True