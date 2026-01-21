"""
Background tasks for scraping functionality.
"""
import os
import re
from pathlib import Path
from django.conf import settings
from django.utils import timezone
from .models import YouTubeScrapeConfig, ScrapeRun
from documents.models import Document


def run_youtube_scrape(scrape_config_id):
    """
    Main function to scrape YouTube channel and create documents.
    
    Args:
        scrape_config_id: ID of the YouTubeScrapeConfig to execute
    """
    try:
        scrape_config = YouTubeScrapeConfig.objects.get(id=scrape_config_id)
    except YouTubeScrapeConfig.DoesNotExist:
        return f"Scrape config {scrape_config_id} not found"
    
    # Create scrape run record
    scrape_run = ScrapeRun.objects.create(
        scrape_config=scrape_config,
        status='running',
        started_at=timezone.now()
    )
    
    try:
        import yt_dlp
        
        # Get search terms
        search_terms = scrape_config.get_search_terms_list()
        
        # Extract channel ID or handle from URL
        channel_id = extract_channel_id(scrape_config.channel_url)
        if not channel_id:
            raise ValueError(f"Could not extract channel ID from URL: {scrape_config.channel_url}")
        
        # Search for videos matching the terms
        videos = search_channel_videos(channel_id, search_terms, scrape_config.max_results_per_scrape)
        
        scrape_run.videos_found = len(videos)
        scrape_run.save()
        
        # Download videos and create documents
        documents_created = 0
        for video_info in videos:
            try:
                document = download_and_create_document(video_info, scrape_config.owner)
                if document:
                    scrape_run.documents.add(document)
                    documents_created += 1
            except Exception as e:
                # Log error but continue with other videos
                error_msg = f"Error processing video {video_info.get('url', 'unknown')}: {str(e)}"
                if scrape_run.error_message:
                    scrape_run.error_message += f"\n{error_msg}"
                else:
                    scrape_run.error_message = error_msg
                scrape_run.save()
        
        scrape_run.documents_created = documents_created
        scrape_run.status = 'completed'
        scrape_run.completed_at = timezone.now()
        scrape_run.save()
        
        return f"Scrape completed: {documents_created} documents created"
        
    except Exception as e:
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
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': True,
        'playlistend': max_results * 2,  # Get more to filter by search terms
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract video URLs from channel
            info = ydl.extract_info(channel_url, download=False)
            
            if 'entries' in info:
                for entry in info['entries']:
                    if entry is None:
                        continue
                    
                    video_title = entry.get('title', '').lower()
                    video_description = entry.get('description', '').lower()
                    
                    # Check if video matches any search term
                    matches = False
                    for term in search_terms:
                        term_lower = term.lower().strip()
                        if term_lower in video_title or term_lower in video_description:
                            matches = True
                            break
                    
                    if matches:
                        video_url = f"https://www.youtube.com/watch?v={entry.get('id', '')}"
                        videos.append({
                            'url': video_url,
                            'title': entry.get('title', 'Untitled'),
                            'description': entry.get('description', ''),
                            'id': entry.get('id', ''),
                        })
                        
                        if len(videos) >= max_results:
                            break
    except Exception as e:
        raise Exception(f"Error searching channel videos: {str(e)}")
    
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
    
    # Setup download path
    media_root = Path(settings.MEDIA_ROOT)
    documents_dir = media_root / 'documents' / timezone.now().strftime('%Y/%m/%d')
    documents_dir.mkdir(parents=True, exist_ok=True)
    
    # Sanitize filename
    safe_title = re.sub(r'[^\w\s-]', '', video_title)[:100]
    safe_title = re.sub(r'[-\s]+', '-', safe_title)
    output_template = str(documents_dir / f"{safe_title}.%(ext)s")
    
    ydl_opts = {
        'format': 'best[ext=mp4]/best',  # Prefer mp4, fallback to best available
        'outtmpl': output_template,
        'quiet': False,
        'no_warnings': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Download video
            info = ydl.extract_info(video_url, download=True)
            
            # Get the actual filename from yt-dlp
            downloaded_filename = ydl.prepare_filename(info)
            downloaded_file = Path(downloaded_filename)
            
            # If file doesn't exist at expected path, search for it
            if not downloaded_file.exists():
                # Try to find the file by extension in the directory
                for ext in ['mp4', 'webm', 'mkv', 'm4a', 'mp3']:
                    potential_file = documents_dir / f"{safe_title}.{ext}"
                    if potential_file.exists():
                        downloaded_file = potential_file
                        break
                
                # If still not found, try to find any file with the video ID
                if not downloaded_file.exists():
                    for file in documents_dir.glob(f"*{video_info.get('id', '')}*"):
                        downloaded_file = file
                        break
                
                # Last resort: find any recently created file in the directory
                if not downloaded_file.exists():
                    files = sorted(documents_dir.glob('*'), key=lambda p: p.stat().st_mtime, reverse=True)
                    if files:
                        downloaded_file = files[0]
            
            if not downloaded_file.exists():
                raise Exception(f"Downloaded file not found for {video_url}. Expected: {downloaded_file}")
            
            # Create document
            relative_path = downloaded_file.relative_to(media_root)
            document = Document.objects.create(
                owner=owner,
                title=video_title,
                description=video_description[:1000] if video_description else '',  # Limit description length
                file=str(relative_path),
                subject='YouTube Scrape',
                is_public=False,
            )
            
            return document
            
    except Exception as e:
        raise Exception(f"Error downloading video {video_url}: {str(e)}")