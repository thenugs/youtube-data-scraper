import requests
import re
from typing import List, Dict, Any

class YouTubeScraper:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.search_url = "https://www.googleapis.com/youtube/v3/search"
        self.videos_url = "https://www.googleapis.com/youtube/v3/videos"
        self.channels_url = "https://www.googleapis.com/youtube/v3/channels"
        self.playlist_items_url = "https://www.googleapis.com/youtube/v3/playlistItems"

    def _parse_duration(self, iso_duration: str) -> str:
        """Mengubah format durasi ISO 8601 (PT1H2M10S) menjadi lebih mudah dibaca (HH:MM:SS)"""
        if not iso_duration:
            return "00:00"
        match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso_duration)
        if not match:
            return iso_duration
        hours, minutes, seconds = match.groups()
        hours = int(hours) if hours else 0
        minutes = int(minutes) if minutes else 0
        seconds = int(seconds) if seconds else 0
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"

    def search_videos(self, keyword: str, max_results: int = 50, page_token: str = None, region_code: str = "", order: str = "relevance", published_after: str = None) -> tuple[List[str], str]:
        """Pencarian dengan filter region, sorting, dan tanggal upload."""
        params = {
            "part": "id",
            "q": keyword,
            "type": "video",
            "maxResults": min(max_results, 50),
            "order": order,
            "key": self.api_key
        }
        if region_code:
            params["regionCode"] = region_code
        if published_after:
            params["publishedAfter"] = published_after
        if page_token:
            params["pageToken"] = page_token
            
        response = requests.get(self.search_url, params=params)
        response.raise_for_status()
        data = response.json()
        
        video_ids = [item["id"]["videoId"] for item in data.get("items", []) if item.get("id", {}).get("videoId")]
        next_page_token = data.get("nextPageToken")
        return video_ids, next_page_token

    def get_video_details(self, video_ids: List[str]) -> List[Dict[str, Any]]:
        """Ambil metadata lengkap termasuk views, likes, comments, durasi."""
        if not video_ids:
            return []
            
        params = {
            "part": "snippet,statistics,contentDetails",
            "id": ",".join(video_ids),
            "key": self.api_key
        }
        
        response = requests.get(self.videos_url, params=params)
        response.raise_for_status()
        data = response.json()
        
        videos = []
        for item in data.get("items", []):
            snippet = item.get("snippet", {})
            statistics = item.get("statistics", {})
            content_details = item.get("contentDetails", {})
            
            video = {
                "video_id": item.get("id"),
                "title": snippet.get("title"),
                "description": snippet.get("description"),
                "tags": snippet.get("tags", []),
                "url": f"https://www.youtube.com/watch?v={item.get('id')}",
                "views": int(statistics.get("viewCount", 0)),
                "likes": int(statistics.get("likeCount", 0)),
                "comments": int(statistics.get("commentCount", 0)),
                "channel_name": snippet.get("channelTitle"),
                "channel_id": snippet.get("channelId"),
                "published_at": snippet.get("publishedAt")[:10], # Ambil YYYY-MM-DD
                "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url"),
                "duration": self._parse_duration(content_details.get("duration"))
            }
            videos.append(video)
            
        return videos

    def scrape(self, keyword: str, total_results: int = 50, region_code: str = "", order: str = "relevance", published_after: str = None) -> List[Dict[str, Any]]:
        """Fungsi utama untuk scraping berdasar keyword."""
        all_video_ids = []
        next_page_token = None
        
        while len(all_video_ids) < total_results:
            fetch_count = min(total_results - len(all_video_ids), 50)
            video_ids, next_page_token = self.search_videos(
                keyword, max_results=fetch_count, page_token=next_page_token, 
                region_code=region_code, order=order, published_after=published_after
            )
            all_video_ids.extend(video_ids)
            
            if not next_page_token or not video_ids:
                break
                
        all_videos = []
        for i in range(0, len(all_video_ids), 50):
            chunk = all_video_ids[i:i+50]
            videos = self.get_video_details(chunk)
            all_videos.extend(videos)
            
        return all_videos

    def get_channel_uploads_playlist_id(self, channel_input: str) -> str:
        """Dapatkan ID Playlist 'Uploads' dari sebuah channel (URL, Handle, atau ID)."""
        # Bersihkan spasi
        channel_input = channel_input.strip()
        
        # 1. Ekstrak handle jika mengandung "@" (misal: URL atau @nama)
        handle = None
        if "@" in channel_input:
            handle = "@" + channel_input.split("@")[-1].split("/")[0].split("?")[0]
            
        # 2. Coba menggunakan forHandle jika formatnya handle
        if handle:
            params = {"part": "contentDetails", "forHandle": handle, "key": self.api_key}
            try:
                resp = requests.get(self.channels_url, params=params)
                data = resp.json()
                if data.get("items"):
                    return data["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
            except:
                pass
                
        # 3. Coba menganggap input adalah Channel ID langsung (UC...)
        if channel_input.startswith("UC"):
            params = {"part": "contentDetails", "id": channel_input, "key": self.api_key}
            try:
                resp = requests.get(self.channels_url, params=params)
                data = resp.json()
                if data.get("items"):
                    return data["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
            except:
                pass
                
        # 4. Fallback: Lakukan pencarian channel
        search_params = {
            "part": "snippet", "q": channel_input, "type": "channel", 
            "maxResults": 1, "key": self.api_key
        }
        try:
            search_resp = requests.get(self.search_url, params=search_params)
            search_data = search_resp.json()
            if search_data.get("items"):
                found_id = search_data["items"][0]["snippet"]["channelId"]
                # Dapatkan playlist upload dari ID yang ditemukan
                params = {"part": "contentDetails", "id": found_id, "key": self.api_key}
                resp = requests.get(self.channels_url, params=params)
                data = resp.json()
                if data.get("items"):
                    return data["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        except:
            pass
            
        return None

    def get_playlist_videos(self, playlist_id: str, max_results: int) -> List[str]:
        """Dapatkan video ID dari sebuah playlist."""
        video_ids = []
        next_page_token = None
        
        while len(video_ids) < max_results:
            fetch_count = min(max_results - len(video_ids), 50)
            params = {
                "part": "snippet",
                "playlistId": playlist_id,
                "maxResults": fetch_count,
                "key": self.api_key
            }
            if next_page_token:
                params["pageToken"] = next_page_token
                
            response = requests.get(self.playlist_items_url, params=params)
            response.raise_for_status()
            data = response.json()
            
            for item in data.get("items", []):
                video_ids.append(item["snippet"]["resourceId"]["videoId"])
                
            next_page_token = data.get("nextPageToken")
            if not next_page_token:
                break
                
        return video_ids

    def scrape_channel(self, channel_id: str, total_results: int = 50) -> List[Dict[str, Any]]:
        """Scrape data video dari sebuah channel ID."""
        playlist_id = self.get_channel_uploads_playlist_id(channel_id)
        if not playlist_id:
            raise ValueError("Channel tidak ditemukan atau tidak memiliki playlist uploads.")
            
        video_ids = self.get_playlist_videos(playlist_id, total_results)
        
        all_videos = []
        for i in range(0, len(video_ids), 50):
            chunk = video_ids[i:i+50]
            videos = self.get_video_details(chunk)
            all_videos.extend(videos)
            
        return all_videos
