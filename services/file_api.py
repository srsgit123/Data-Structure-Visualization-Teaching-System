import json
from typing import Any, Callable, Dict, List

from PyQt5.QtCore import QObject, QUrl, QUrlQuery
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

from config import API_BASE_URL

OnOkVoid = Callable[[], None]
OnErr = Callable[[str], None]
OnOkCreate = Callable[[int, str], None]
OnOkList = Callable[[List[Dict[str, Any]]], None]
OnOkDetail = Callable[[Dict[str, Any]], None]


def _read_reply_text(reply: QNetworkReply) -> str:
    return bytes(reply.readAll()).decode("utf-8", errors="replace")


def _normalize_file_row(item: Dict[str, Any]) -> Dict[str, Any]:
    fid = item.get("file_id", item.get("id"))
    name = item.get("filename", item.get("name", ""))
    created = item.get("created_at", item.get("create_time", item.get("created", "")))
    updated = item.get("updated_at", item.get("update_time", item.get("updated", "")))
    return {
        "file_id": int(fid) if fid is not None else None,
        "filename": str(name) if name is not None else "",
        "created_at": str(created) if created is not None else "",
        "updated_at": str(updated) if updated is not None else "",
    }


def _parse_list_payload(text: str) -> List[Dict[str, Any]]:
    text = text.strip()
    if not text:
        return []
    data = json.loads(text)
    if isinstance(data, list):
        raw_list = data
    elif isinstance(data, dict):
        raw_list = None
        for key in ("data", "files", "list", "items", "records"):
            v = data.get(key)
            if isinstance(v, list):
                raw_list = v
                break
        if raw_list is None:
            raw_list = []
    else:
        raw_list = []
    out = []
    for item in raw_list:
        if isinstance(item, dict):
            out.append(_normalize_file_row(item))
    return out


def parse_detail_to_canvas_dict(text: str) -> Dict[str, Any]:
    """
    将 GET /api/file/detail 的响应体解析为画布可用的 dict（含 nodes/edges/containers）。
    兼容：根级画布、根级 json_content 字符串、data 为字符串、
    data 为对象且含 nodes、data 为对象且含 json_content（服务端常用）、以及 body 多层 JSON 字符串。
    """
    text = text.strip()
    if not text:
        raise ValueError("响应为空")

    data = json.loads(text)
    # 兼容 body 为「整图 JSON 的转义字符串」
    while isinstance(data, str):
        data = json.loads(data)

    if not isinstance(data, dict):
        raise ValueError("响应格式不是 JSON 对象")

    if data.get("code") is not None and data.get("code") != 200:
        raise ValueError(str(data.get("msg", f"服务端返回 code={data.get('code')}")))

    inner = None
    if "json_content" in data and isinstance(data["json_content"], str):
        inner = json.loads(data["json_content"])
    elif "data" in data and isinstance(data["data"], str):
        inner = json.loads(data["data"])
    elif "data" in data and isinstance(data["data"], dict):
        nested = data["data"]
        if "json_content" in nested and isinstance(nested["json_content"], str):
            inner = json.loads(nested["json_content"])
        elif "nodes" in nested:
            inner = nested
    elif "nodes" in data:
        inner = data

    while isinstance(inner, str):
        inner = json.loads(inner)

    if not isinstance(inner, dict):
        raise ValueError("无法解析画布 JSON")

    return inner


class FileApiClient(QObject):
    """使用 QNetworkAccessManager 调用文件相关 REST 接口。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.nam = QNetworkAccessManager(self)

    def create_file(
        self,
        user_id: int,
        filename: str,
        json_content: str,
        on_ok: OnOkCreate,
        on_err: OnErr,
    ) -> None:
        url = QUrl(f"{API_BASE_URL}/api/file/create")
        request = QNetworkRequest(url)
        request.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
        body = json.dumps(
            {
                "user_id": int(user_id),
                "filename": filename,
                "json_content": json_content,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        reply = self.nam.post(request, body)
        reply.finished.connect(
            lambda r=reply, ok=on_ok, err=on_err: self._on_create_finished(r, ok, err)
        )

    def _on_create_finished(
        self, reply: QNetworkReply, on_ok: OnOkCreate, on_err: OnErr
    ) -> None:
        try:
            if reply.error() != QNetworkReply.NoError:
                on_err(reply.errorString() or "网络错误")
                return
            raw = _read_reply_text(reply)
            data = json.loads(raw)
            if data.get("code") == 200:
                fid = data.get("file_id")
                if fid is None:
                    on_err("响应缺少 file_id")
                else:
                    on_ok(int(fid), str(data.get("msg", "文件保存成功")))
            else:
                on_err(str(data.get("msg", "保存失败")))
        except json.JSONDecodeError:
            on_err("服务器返回不是合法 JSON")
        except Exception as e:
            on_err(str(e))
        finally:
            reply.deleteLater()

    def list_files(self, user_id: int, on_ok: OnOkList, on_err: OnErr) -> None:
        url = QUrl(f"{API_BASE_URL}/api/file/list/{int(user_id)}")
        request = QNetworkRequest(url)
        reply = self.nam.get(request)
        reply.finished.connect(
            lambda r=reply, ok=on_ok, err=on_err: self._on_list_finished(r, ok, err)
        )

    def _on_list_finished(
        self, reply: QNetworkReply, on_ok: OnOkList, on_err: OnErr
    ) -> None:
        try:
            if reply.error() != QNetworkReply.NoError:
                on_err(reply.errorString() or "网络错误")
                return
            raw = _read_reply_text(reply)
            rows = _parse_list_payload(raw)
            on_ok(rows)
        except json.JSONDecodeError:
            on_err("服务器返回不是合法 JSON")
        except Exception as e:
            on_err(str(e))
        finally:
            reply.deleteLater()

    def get_file_detail(
        self, file_id: int, on_ok: OnOkDetail, on_err: OnErr
    ) -> None:
        url = QUrl(f"{API_BASE_URL}/api/file/detail/{int(file_id)}")
        request = QNetworkRequest(url)
        reply = self.nam.get(request)
        reply.finished.connect(
            lambda r=reply, ok=on_ok, err=on_err: self._on_detail_finished(r, ok, err)
        )

    def _on_detail_finished(
        self, reply: QNetworkReply, on_ok: OnOkDetail, on_err: OnErr
    ) -> None:
        try:
            if reply.error() != QNetworkReply.NoError:
                on_err(reply.errorString() or "网络错误")
                return
            raw = _read_reply_text(reply)
            canvas_dict = parse_detail_to_canvas_dict(raw)
            on_ok(canvas_dict)
        except json.JSONDecodeError as e:
            on_err(f"JSON 解析失败: {e}")
        except ValueError as e:
            on_err(str(e))
        except Exception as e:
            on_err(str(e))
        finally:
            reply.deleteLater()

    def delete_file(
        self, user_id: int, file_id: int, on_ok: OnOkVoid, on_err: OnErr
    ) -> None:
        url = QUrl(f"{API_BASE_URL}/api/file/delete")
        query = QUrlQuery()
        query.addQueryItem("file_id", str(int(file_id)))
        query.addQueryItem("user_id", str(int(user_id)))
        url.setQuery(query)
        request = QNetworkRequest(url)
        reply = self.nam.post(request, b"")
        reply.finished.connect(
            lambda r=reply, ok=on_ok, err=on_err: self._on_delete_finished(r, ok, err)
        )

    def _on_delete_finished(
        self, reply: QNetworkReply, on_ok: OnOkVoid, on_err: OnErr
    ) -> None:
        try:
            if reply.error() != QNetworkReply.NoError:
                on_err(reply.errorString() or "网络错误")
                return
            raw = _read_reply_text(reply)
            data = json.loads(raw)
            if data.get("code") == 200:
                on_ok()
            else:
                on_err(str(data.get("msg", "删除失败")))
        except json.JSONDecodeError:
            on_err("服务器返回不是合法 JSON")
        except Exception as e:
            on_err(str(e))
        finally:
            reply.deleteLater()
