import logging
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound

from scraper.models import ContentItem, Source
from scraper.extractors.base_extractor import BaseExtractor
from utils import categorize_technik, estimate_difficulty, slugify

class YouTubeExtractor(BaseExtractor):
    """Extract video metadata and transcripts from YouTube channels"""

    def extract(self) -> List[ContentItem]:
        """Fetch videos from YouTube channel"""
        items = []

        try:
            self.logger.info(f"Scraping YouTube channel: {self.source.name}")

            # Extract channel ID or URL from base_url
            channel_identifier = self._extract_channel_id(self.source.base_url)

            # Fetch video list with yt-dlp
            videos = self._fetch_videos(channel_identifier)

            if not videos:
                self.logger.warning(f"No videos found on {self.source.name}")
                return items

            self.logger.info(f"Found {len(videos)} videos on {self.source.name}")

            # Limit videos (configurable)
            scraper_config = self.config.get("scraper", {})
            max_videos = scraper_config.get("youtube", {}).get("max_videos_per_channel")
            if max_videos:
                videos = videos[:max_videos]

            # Process each video
            for video in videos:
                try:
                    item = self._process_video(video)
                    if item:
                        items.append(item)
                except Exception as e:
                    self.logger.warning(f"Error processing video {video.get('id')}: {e}")
                    continue

            self.logger.info(f"Successfully extracted {len(items)} items from {self.source.name}")
            return items

        except Exception as e:
            self.logger.error(f"Error scraping YouTube channel {self.source.name}: {e}")
            return []

    def _extract_channel_id(self, url: str) -> str:
        """Extract channel ID or user from YouTube URL"""
        if "/c/" in url:
            return url.split("/c/")[1].split("/")[0]
        elif "/user/" in url:
            return url.split("/user/")[1].split("/")[0]
        elif "/channel/" in url:
            return url.split("/channel/")[1].split("/")[0]
        else:
            # Assume it's already a channel ID or name
            return url.split("/")[-1]

    def _fetch_videos(self, channel_identifier: str) -> List[Dict[str, Any]]:
        """Fetch video list from channel using yt-dlp"""
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "skip_download": True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(f"https://www.youtube.com/c/{channel_identifier}", download=False)
                return info.get("entries", [])[:20]  # Limit to 20 videos
            except Exception as e:
                self.logger.error(f"yt-dlp error for {channel_identifier}: {e}")
                return []

    def _process_video(self, video_info: Dict[str, Any]) -> Optional[ContentItem]:
        """Process single video: fetch metadata + transcript"""
        video_id = video_info.get("id")
        title = video_info.get("title", "Unknown")
        duration = video_info.get("duration")

        self.logger.debug(f"Processing video: {title} ({video_id})")

        # Fetch transcript
        transcript_content = ""
        transcript_available = False

        scraper_config = self.config.get("scraper", {})
        download_transcripts = scraper_config.get("youtube", {}).get("download_transcripts", True)

        if download_transcripts:
            transcript_content, transcript_available = self._fetch_transcript(video_id)

        # Build content
        if transcript_available:
            content = f"## Video-Transkript\n\n{transcript_content}"
            video_type = "transcript_extracted"
        else:
            description = video_info.get("description", "")
            content = f"## Video-Beschreibung\n\n{description}\n\n*Transkript nicht verfügbar*"
            video_type = "metadata_only"

        # Auto-categorize
        categories = {
            "trainingsphase": "Grundlagentraining",
            "technik": categorize_technik(f"{title} {content[:500]}"),
            "schwierigkeit": estimate_difficulty(f"{title} {content[:300]}"),
            "trainingsart": "Video-Tutorial"
        }

        # Create item
        item = self._create_item(
            title=title,
            content=content,
            source_url=f"https://www.youtube.com/watch?v={video_id}",
            categories=categories,
            duration_minutes=duration // 60 if duration else None,
            tags=categorize_technik(title),
            video_id=video_id,
            video_type=video_type
        )

        self.logger.debug(f"Created item: {item.id} ({video_type})")
        return item

    def _fetch_transcript(self, video_id: str) -> tuple[str, bool]:
        """Fetch and format video transcript"""
        try:
            # Try to fetch transcript (German first, then English)
            transcript = None
            languages = ["de", "en"]

            try:
                transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=languages)
            except NoTranscriptFound:
                # Try to get available transcripts and pick first
                transcripts = YouTubeTranscriptApi.list_transcripts(video_id)
                if transcripts:
                    transcript = transcripts.find_transcript(["de", "en"]).fetch()

            if not transcript:
                self.logger.debug(f"No transcript found for {video_id}")
                return "", False

            # Format transcript
            content = "\n".join([f"[{int(entry['start']//60):02d}:{int(entry['start']%60):02d}] {entry['text']}"
                                for entry in transcript])

            return content, True

        except (TranscriptsDisabled, Exception) as e:
            self.logger.debug(f"Could not fetch transcript for {video_id}: {e}")
            return "", False
