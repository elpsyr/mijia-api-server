from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from .config import settings
from .schemas import (
    DeviceActionRunRequest,
    DeviceActionRunResponse,
    DeviceListResponse,
    DeviceModelInfoResponse,
    DevicePropertyBatchRequest,
    DevicePropertyBatchResponse,
    DevicePropertyBatchResult,
    ErrorResponse,
    DevicePropertyResponse,
    DevicePropertySetRequest,
    DevicePropertySetResponse,
    HealthResponse,
    LoginResponse,
)
from .service import (
    AuthenticationRequiredError,
    DependencyNotInstalledError,
    service,
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url=settings.docs_url,
    openapi_url=settings.openapi_url,
    description="API server for Xiaomi Mijia devices built on top of mijiaAPI.",
)

common_error_responses = {
    400: {"model": ErrorResponse, "description": "Bad request."},
    401: {"model": ErrorResponse, "description": "Authentication required."},
    500: {"model": ErrorResponse, "description": "Internal server error."},
}


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    return HealthResponse()


@app.get("/login", response_model=LoginResponse, tags=["auth"], responses={500: common_error_responses[500]})
def login() -> LoginResponse:
    try:
        logged_in, qr_url, detail = service.start_login()
    except DependencyNotInstalledError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return LoginResponse(logged_in=logged_in, qr_url=qr_url, detail=detail)


@app.get("/assets/qr.png", tags=["auth"], include_in_schema=False)
def qr_image() -> FileResponse:
    qr_file = service.current_qr_file()
    if not qr_file:
        raise HTTPException(status_code=404, detail="QR code image not generated yet.")
    return FileResponse(Path(qr_file), media_type="image/png")


@app.get("/devices", response_model=DeviceListResponse, tags=["devices"], responses={401: common_error_responses[401], 500: common_error_responses[500]})
def devices() -> DeviceListResponse:
    try:
        return DeviceListResponse(devices=service.list_devices())
    except DependencyNotInstalledError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except AuthenticationRequiredError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get(
    "/device-models/{device_model}/info",
    response_model=DeviceModelInfoResponse,
    tags=["devices"],
    responses={500: common_error_responses[500]},
)
def get_device_model_info(device_model: str) -> DeviceModelInfoResponse:
    try:
        info = service.get_device_info(device_model)
    except DependencyNotInstalledError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return DeviceModelInfoResponse(model=device_model, info=info)


@app.get(
    "/devices/{did}/properties/{prop_name}",
    response_model=DevicePropertyResponse,
    tags=["devices"],
    responses=common_error_responses,
)
def get_device_property(did: str, prop_name: str) -> DevicePropertyResponse:
    try:
        value = service.get_property(did=did, prop_name=prop_name)
    except DependencyNotInstalledError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except AuthenticationRequiredError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return DevicePropertyResponse(did=did, property=prop_name, value=value)


@app.post(
    "/devices/properties/batch",
    response_model=DevicePropertyBatchResponse,
    tags=["devices"],
    responses=common_error_responses,
)
def get_device_properties(payload: DevicePropertyBatchRequest) -> DevicePropertyBatchResponse:
    try:
        items = service.get_properties([item.model_dump() for item in payload.items])
    except DependencyNotInstalledError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except AuthenticationRequiredError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return DevicePropertyBatchResponse(
        items=[DevicePropertyBatchResult(**item) for item in items]
    )


@app.put(
    "/devices/{did}/properties/{prop_name}",
    response_model=DevicePropertySetResponse,
    tags=["devices"],
    responses=common_error_responses,
)
def set_device_property(did: str, prop_name: str, payload: DevicePropertySetRequest) -> DevicePropertySetResponse:
    try:
        value = service.set_property(did=did, prop_name=prop_name, value=payload.value)
    except DependencyNotInstalledError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except AuthenticationRequiredError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return DevicePropertySetResponse(did=did, property=prop_name, value=value)


@app.post(
    "/devices/{did}/actions/run",
    response_model=DeviceActionRunResponse,
    tags=["devices"],
    responses=common_error_responses,
)
def run_device_action(did: str, payload: DeviceActionRunRequest) -> DeviceActionRunResponse:
    try:
        result = service.run_action(did=did, siid=payload.siid, aiid=payload.aiid, in_params=payload.in_params)
    except DependencyNotInstalledError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except AuthenticationRequiredError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return DeviceActionRunResponse(**result)
