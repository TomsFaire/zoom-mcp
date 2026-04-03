"""
Zoom Recordings Resource

This module provides resource definitions for Zoom recordings.
"""

import logging
from typing import Any, Dict, Optional

from pydantic import BaseModel

from zoom_mcp.auth.zoom_auth import ZoomAuth
from zoom_mcp.zoom_api.errors import raise_for_zoom_response

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class RecordingListParams(BaseModel):
    """Parameters for listing recordings."""
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    page_size: int = 30
    page_number: int = 1


class RecordingResource:
    """Resource for interacting with Zoom recordings."""

    def __init__(self, auth_manager: ZoomAuth):
        """
        Initialize the recording resource.
        
        Args:
            auth_manager: The Zoom authentication manager
        """
        self.auth_manager = auth_manager
        logger.info("RecordingResource initialized with auth manager")
    
    async def list_recordings(self, params: RecordingListParams) -> Dict[str, Any]:
        """
        List recordings from Zoom.
        
        Args:
            params: Parameters for listing recordings
            
        Returns:
            Dict containing the list of recordings
        """
        try:
            access_token = self.auth_manager.get_access_token()

            account_id = self.auth_manager.account_id
            if not account_id:
                raise ValueError("Account ID is required but not provided in auth manager")

            base = self.auth_manager.api_base_url
            api_url = f"{base}/v2/accounts/{account_id}/recordings"
            
            # Add query parameters
            query_params = {}
            if params.from_date:
                query_params["from"] = params.from_date
            if params.to_date:
                query_params["to"] = params.to_date
            query_params["page_size"] = params.page_size
            query_params["page_number"] = params.page_number
            
            # Make the API request
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            # Use httpx for async HTTP requests
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get(api_url, headers=headers, params=query_params)
                raise_for_zoom_response(response, context="list recordings")
                return response.json()
        
        except Exception as e:
            logger.error(f"Error listing recordings: {str(e)}")
            raise
    
    async def get_recording(self, recording_id: str) -> Dict[str, Any]:
        """
        Get a specific recording from Zoom.
        
        Args:
            recording_id: The ID of the recording to retrieve
            
        Returns:
            Dict containing the recording details
        """
        try:
            access_token = self.auth_manager.get_access_token()

            account_id = self.auth_manager.account_id
            if not account_id:
                raise ValueError("Account ID is required but not provided in auth manager")

            base = self.auth_manager.api_base_url
            api_url = f"{base}/v2/accounts/{account_id}/recordings/{recording_id}"
            
            # Make the API request
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            # Use httpx for async HTTP requests
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get(api_url, headers=headers)
                raise_for_zoom_response(response, context="get recording")
                return response.json()
        
        except Exception as e:
            logger.error(f"Error getting recording: {str(e)}")
            raise 