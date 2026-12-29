"""The REST route that returns the file of a document to the preview."""

from appkit_auth.fastapi import RequiredSession
from appkit_commons.registry import service_registry
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from runewright_projects import ProjectNotFoundError

from runewright_documents.backend.models import DocumentNotFoundError
from runewright_documents.backend.services import DocumentService

router = APIRouter()

_HEADERS = {
    # The file never changes, but only this person may keep it.
    "Cache-Control": "private, max-age=3600",
    # Somebody who opens the address gets a download and never a running page.
    "Content-Security-Policy": "sandbox",
    "X-Content-Type-Options": "nosniff",
}


@router.get("/api/projects/{project_slug}/documents/{document_id}/file")
async def document_file(
    project_slug: str, document_id: int, user: RequiredSession
) -> FileResponse:
    """Return the file as it was uploaded, for each member of the project."""
    documents = service_registry().get(DocumentService)
    try:
        file = await documents.file(user.user_id, project_slug, document_id)
    except ProjectNotFoundError, DocumentNotFoundError:
        raise HTTPException(status_code=404) from None
    if not file.path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(
        file.path, media_type=file.media_type, filename=file.name, headers=_HEADERS
    )
