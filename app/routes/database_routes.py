from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException

from app.database.connection import get_database
from app.schemas.test_schema import TestRecordCreate

router = APIRouter(prefix="/api/database", tags=["Database"])


# CREATE - Insert a test record
@router.post("/test")
async def create_test_record(record: TestRecordCreate, db=Depends(get_database)):
    collection = db["test_records"]

    document = {
        "title": record.title,
        "description": record.description,
        "created_at": datetime.now(timezone.utc),
    }

    result = await collection.insert_one(document)

    return {
        "success": True,
        "message": "Test record created successfully",
        "record_id": str(result.inserted_id),
    }


# READ - Retrieve test records
@router.get("/test")
async def get_test_records(db=Depends(get_database)):
    collection = db["test_records"]

    cursor = collection.find().sort("_id", -1).limit(50)

    records = []

    async for document in cursor:
        document["_id"] = str(document["_id"])
        records.append(document)

    return {"success": True, "count": len(records), "records": records}


# DELETE - Delete a test record
@router.delete("/test/{record_id}")
async def delete_test_record(record_id: str, db=Depends(get_database)):
    collection = db["test_records"]

    try:
        object_id = ObjectId(record_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid record ID")

    result = await collection.delete_one({"_id": object_id})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Test record not found")

    return {"success": True, "message": "Test record deleted successfully"}
