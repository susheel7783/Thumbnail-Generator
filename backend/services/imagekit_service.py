from imagekitio import ImageKit
from config import IMAGKIT_PRIVATE_KEY, IMAGEKIT_URL_ENDPOINT

imagekit=ImageKit(private_key=IMAGEKIT_PRIVATE_KEY)

def upload_file(file_bytes: bytes, file_name: str, folder: str,content_type: str="image/png")->str:
    """Uploads a file to ImageKit and returns the URL of the uploaded file."""
    result=imagekit.files.upload(
        file=(file_bytes, file_name,content_type),
        file_name=file_name, 
        folder=folder, 
        is_private_file=False,
        use_unique_file_name=True
        )
    return result.URL

def get_variants(base_url: str)->dict:
    """Generates URLs for different variants of an image based on the provided base URL and variant specifications."""
    return {
        "youtube":f"{base_url}?tr=w-1280,h-720,c-maintain_ratio,fo-auto",
        "shorts":f"{base_url}?tr=w-1080,h-1920,c-maintain_ratio,fo-auto",
        "square":f"{base_url}?tr=w-1080,h-1080,c-maintain_ratio,fo-auto",
    }
        
