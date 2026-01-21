"""
Background tasks for scraping functionality.
"""
import os
import re
import logging
from pathlib import Path
from django.conf import settings
from django.utils import timezone
from .models import YouTubeScrapeConfig, ScrapeRun
from documents.models import Document

logger = logging.getLogger(__name__)


def run_youtube_scrape(scrape_config_id):
    """
    Main function to scrape YouTube channel and create documents.
    
    Args:
        scrape_config_id: ID of the YouTubeScrapeConfig to execute
    """
    logger.info(f"[SCRAPE START] Starting scrape for config ID: {scrape_config_id}")
    
    try:
        scrape_config = YouTubeScrapeConfig.objects.get(id=scrape_config_id)
        logger.info(f"[SCRAPE START] Config found: '{scrape_config.name}' - Channel: {scrape_config.channel_url}")
    except YouTubeScrapeConfig.DoesNotExist:
        logger.error(f"[SCRAPE ERROR] Scrape config {scrape_config_id} not found")
        return f"Scrape config {scrape_config_id} not found"
    
    # Create scrape run record
    scrape_run = ScrapeRun.objects.create(
        scrape_config=scrape_config,
        status='running',
        started_at=timezone.now()
    )
    logger.info(f"[SCRAPE START] Created ScrapeRun record (ID: {scrape_run.id})")
    
    try:
        import yt_dlp
        
        # Get search terms
        search_terms = scrape_config.get_search_terms_list()
        logger.info(f"[SEARCH TERMS] Search terms: {search_terms if search_terms else 'None (will match all videos)'}")
        logger.info(f"[SEARCH SETTINGS] Max results per scrape: {scrape_config.max_results_per_scrape}")
        
        # Extract channel ID or handle from URL
        logger.info(f"[CHANNEL EXTRACTION] Extracting channel ID from URL: {scrape_config.channel_url}")
        channel_id = extract_channel_id(scrape_config.channel_url)
        if not channel_id:
            raise ValueError(f"Could not extract channel ID from URL: {scrape_config.channel_url}")
        logger.info(f"[CHANNEL EXTRACTION] Extracted channel ID: {channel_id}")
        
        # Search for videos matching the terms
        logger.info(f"[VIDEO SEARCH] Starting video search for channel: {channel_id}")
        videos = search_channel_videos(channel_id, search_terms, scrape_config.max_results_per_scrape)
        
        logger.info(f"[VIDEO SEARCH] Found {len(videos)} matching videos")
        scrape_run.videos_found = len(videos)
        scrape_run.save()
        
        if len(videos) == 0:
            logger.warning(f"[VIDEO SEARCH] No videos found matching search criteria")
        
        # Download videos and create documents
        logger.info(f"[DOWNLOAD] Starting download of {len(videos)} videos")
        documents_created = 0
        for idx, video_info in enumerate(videos, 1):
            try:
                logger.info(f"[DOWNLOAD {idx}/{len(videos)}] Processing: {video_info.get('title', 'Unknown')} - {video_info.get('url', 'Unknown')}")
                document = download_and_create_document(video_info, scrape_config.owner)
                if document:
                    scrape_run.documents.add(document)
                    documents_created += 1
                    logger.info(f"[DOWNLOAD {idx}/{len(videos)}] ✓ Successfully created document: {document.title} (ID: {document.id})")
                else:
                    logger.warning(f"[DOWNLOAD {idx}/{len(videos)}] ✗ Document creation returned None")
            except Exception as e:
                # Log error but continue with other videos
                error_msg = f"Error processing video {video_info.get('url', 'unknown')}: {str(e)}"
                logger.error(f"[DOWNLOAD {idx}/{len(videos)}] ✗ ERROR: {error_msg}")
                if scrape_run.error_message:
                    scrape_run.error_message += f"\n{error_msg}"
                else:
                    scrape_run.error_message = error_msg
                scrape_run.save()
        
        logger.info(f"[SCRAPE COMPLETE] Successfully created {documents_created} out of {len(videos)} videos")
        scrape_run.documents_created = documents_created
        scrape_run.status = 'completed'
        scrape_run.completed_at = timezone.now()
        scrape_run.save()
        
        result_msg = f"Scrape completed: {documents_created} documents created"
        logger.info(f"[SCRAPE COMPLETE] {result_msg}")
        return result_msg
        
    except Exception as e:
        logger.error(f"[SCRAPE ERROR] Scrape failed: {str(e)}", exc_info=True)
        scrape_run.status = 'failed'
        scrape_run.error_message = str(e)
        scrape_run.completed_at = timezone.now()
        scrape_run.save()
        return f"Scrape failed: {str(e)}"


def extract_channel_id(channel_url):
    """
    Extract channel ID or handle from YouTube URL.
    
    Supports formats:
    - https://www.youtube.com/@channelname
    - https://www.youtube.com/channel/CHANNEL_ID
    - https://www.youtube.com/c/channelname
    - https://www.youtube.com/user/username
    """
    # Handle @username format
    match = re.search(r'youtube\.com/@([^/?]+)', channel_url)
    if match:
        return f"@{match.group(1)}"
    
    # Handle /channel/CHANNEL_ID format
    match = re.search(r'youtube\.com/channel/([^/?]+)', channel_url)
    if match:
        return match.group(1)
    
    # Handle /c/channelname format
    match = re.search(r'youtube\.com/c/([^/?]+)', channel_url)
    if match:
        return f"c/{match.group(1)}"
    
    # Handle /user/username format
    match = re.search(r'youtube\.com/user/([^/?]+)', channel_url)
    if match:
        return f"user/{match.group(1)}"
    
    return None


def search_channel_videos(channel_id, search_terms, max_results=10):
    """
    Search for videos in a channel matching the search terms.
    
    Args:
        channel_id: Channel identifier (ID, handle, etc.)
        search_terms: List of search terms
        max_results: Maximum number of videos to return
    
    Returns:
        List of video info dictionaries
    """
    import yt_dlp
    
    videos = []
    
    # Build channel URL
    if channel_id.startswith('@'):
        channel_url = f"https://www.youtube.com/{channel_id}/videos"
    elif channel_id.startswith('c/') or channel_id.startswith('user/'):
        channel_url = f"https://www.youtube.com/{channel_id}/videos"
    else:
        channel_url = f"https://www.youtube.com/channel/{channel_id}/videos"
    
    logger.info(f"[VIDEO SEARCH] Channel URL: {channel_url}")
    logger.info(f"[VIDEO SEARCH] Fetching up to {max_results * 2} videos from channel for filtering")
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': True,
        'playlistend': max_results * 2,  # Get more to filter by search terms
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract video URLs from channel
            logger.info(f"[VIDEO SEARCH] Extracting video list from channel...")
            info = ydl.extract_info(channel_url, download=False)
            
            total_videos_found = 0
            videos_checked = 0
            
            if 'entries' in info:
                entries = [e for e in info['entries'] if e is not None]
                total_videos_found = len(entries)
                logger.info(f"[VIDEO SEARCH] Found {total_videos_found} total videos in channel")
                
                # If no search terms, return all videos up to max_results
                if not search_terms:
                    logger.info(f"[VIDEO SEARCH] No search terms specified - returning first {max_results} videos")
                    for entry in entries[:max_results]:
                        video_url = f"https://www.youtube.com/watch?v={entry.get('id', '')}"
                        video_title = entry.get('title', 'Untitled')
                        videos.append({
                            'url': video_url,
                            'title': video_title,
                            'description': entry.get('description', ''),
                            'id': entry.get('id', ''),
                        })
                        logger.info(f"[VIDEO SEARCH] ✓ Added (no filter): {video_title}")
                    logger.info(f"[VIDEO SEARCH] Returning {len(videos)} videos (no search filter)")
                    return videos
                
                # Filter by search terms
                logger.info(f"[VIDEO SEARCH] Filtering videos by search terms: {search_terms}")
                for entry in entries:
                    if entry is None:
                        continue
                    
                    videos_checked += 1
                    video_title = entry.get('title', 'Untitled')
                    video_id = entry.get('id', '')
                    video_description = entry.get('description', '').lower()
                    video_title_lower = video_title.lower()
                    
                    # Check if video matches any search term
                    matches = False
                    matched_term = None
                    for term in search_terms:
                        term_lower = term.lower().strip()
                        if term_lower in video_title_lower or term_lower in video_description:
                            matches = True
                            matched_term = term
                            break
                    
                    if matches:
                        video_url = f"https://www.youtube.com/watch?v={video_id}"
                        videos.append({
                            'url': video_url,
                            'title': video_title,
                            'description': entry.get('description', ''),
                            'id': video_id,
                        })
                        logger.info(f"[VIDEO SEARCH] ✓ MATCH ({matched_term}): {video_title} (ID: {video_id})")
                        
                        if len(videos) >= max_results:
                            logger.info(f"[VIDEO SEARCH] Reached max_results limit ({max_results})")
                            break
                    else:
                        logger.debug(f"[VIDEO SEARCH] ✗ No match: {video_title}")
                
                logger.info(f"[VIDEO SEARCH] Checked {videos_checked} videos, found {len(videos)} matches")
            else:
                logger.warning(f"[VIDEO SEARCH] No 'entries' found in channel info. Channel may be empty or inaccessible.")
                
    except Exception as e:
        logger.error(f"[VIDEO SEARCH] Error searching channel videos: {str(e)}", exc_info=True)
        raise Exception(f"Error searching channel videos: {str(e)}")
    
    logger.info(f"[VIDEO SEARCH] Returning {len(videos)} matching videos")
    return videos


def download_and_create_document(video_info, owner):
    """
    Download a YouTube video and create a Document entry.
    
    Args:
        video_info: Dictionary with video information (url, title, description, id)
        owner: User who owns the document
    
    Returns:
        Document instance or None if failed
    """
    import yt_dlp
    
    video_url = video_info['url']
    video_title = video_info['title']
    video_description = video_info.get('description', '')
    video_id = video_info.get('id', 'unknown')
    
    logger.info(f"[DOWNLOAD] Starting download: {video_title}")
    logger.info(f"[DOWNLOAD] Video URL: {video_url}")
    logger.info(f"[DOWNLOAD] Video ID: {video_id}")
    
    # Setup download path
    media_root = Path(settings.MEDIA_ROOT)
    documents_dir = media_root / 'documents' / timezone.now().strftime('%Y/%m/%d')
    documents_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"[DOWNLOAD] Download directory: {documents_dir}")
    
    # Sanitize filename
    safe_title = re.sub(r'[^\w\s-]', '', video_title)[:100]
    safe_title = re.sub(r'[-\s]+', '-', safe_title)
    output_template = str(documents_dir / f"{safe_title}.%(ext)s")
    logger.info(f"[DOWNLOAD] Output template: {output_template}")
    
    ydl_opts = {
        'format': 'best[ext=mp4]/best',  # Prefer mp4, fallback to best available
        'outtmpl': output_template,
        'quiet': False,
        'no_warnings': False,
    }
    
    try:
        logger.info(f"[DOWNLOAD] Extracting video info and downloading...")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Download video
            info = ydl.extract_info(video_url, download=True)
            logger.info(f"[DOWNLOAD] Video info extracted, download initiated")
            
            # Get the actual filename from yt-dlp
            downloaded_filename = ydl.prepare_filename(info)
            downloaded_file = Path(downloaded_filename)
            logger.info(f"[DOWNLOAD] Expected filename: {downloaded_file}")
            
            # If file doesn't exist at expected path, search for it
            if not downloaded_file.exists():
                logger.warning(f"[DOWNLOAD] File not found at expected path, searching...")
                # Try to find the file by extension in the directory
                for ext in ['mp4', 'webm', 'mkv', 'm4a', 'mp3']:
                    potential_file = documents_dir / f"{safe_title}.{ext}"
                    if potential_file.exists():
                        downloaded_file = potential_file
                        logger.info(f"[DOWNLOAD] Found file by extension: {downloaded_file}")
                        break
                
                # If still not found, try to find any file with the video ID
                if not downloaded_file.exists():
                    logger.info(f"[DOWNLOAD] Searching for file with video ID: {video_id}")
                    for file in documents_dir.glob(f"*{video_id}*"):
                        downloaded_file = file
                        logger.info(f"[DOWNLOAD] Found file by video ID: {downloaded_file}")
                        break
                
                # Last resort: find any recently created file in the directory
                if not downloaded_file.exists():
                    logger.warning(f"[DOWNLOAD] Using last resort: finding most recently created file")
                    files = sorted(documents_dir.glob('*'), key=lambda p: p.stat().st_mtime, reverse=True)
                    if files:
                        downloaded_file = files[0]
                        logger.info(f"[DOWNLOAD] Using most recent file: {downloaded_file}")
            
            if not downloaded_file.exists():
                raise Exception(f"Downloaded file not found for {video_url}. Expected: {downloaded_file}")
            
            logger.info(f"[DOWNLOAD] ✓ File found: {downloaded_file}")
            file_size = downloaded_file.stat().st_size / (1024 * 1024)  # Size in MB
            logger.info(f"[DOWNLOAD] File size: {file_size:.2f} MB")
            
            # Create document
            relative_path = downloaded_file.relative_to(media_root)
            logger.info(f"[DOWNLOAD] Creating document entry with relative path: {relative_path}")
            document = Document.objects.create(
                owner=owner,
                title=video_title,
                description=video_description[:1000] if video_description else '',  # Limit description length
                file=str(relative_path),
                subject='YouTube Scrape',
                is_public=False,
            )
            logger.info(f"[DOWNLOAD] ✓ Document created successfully (ID: {document.id})")
            
            return document
            
    except Exception as e:
        logger.error(f"[DOWNLOAD] ✗ Error downloading video {video_url}: {str(e)}", exc_info=True)
        raise Exception(f"Error downloading video {video_url}: {str(e)}")