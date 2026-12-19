from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
import html
import json
import os
import re

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
BACKEND = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

FRONTEND_PORT = int(os.getenv("PORT", "5500"))

# Seconds to wait for the backend. Render free-tier services sleep when idle and
# can take up to ~60s to wake up, so production should set this higher than 15.
BACKEND_TIMEOUT = float(os.getenv("BACKEND_TIMEOUT", "15"))


class APIError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def escape(value):
    return html.escape(str(value), quote=True)


def format_indian_number(value):
    value = str(int(value))
    if len(value) <= 3:
        return value
    last_three = value[-3:]
    remaining = value[:-3]
    groups = []
    while remaining:
        groups.insert(0, remaining[-2:])
        remaining = remaining[:-2]
    return ",".join(groups + [last_three])


def api_error_message(data, fallback):
    if isinstance(data, dict):
        detail = data.get("detail") or data.get("message") or fallback
    else:
        detail = fallback
    if isinstance(detail, list):
        messages = []
        for item in detail:
            if isinstance(item, dict):
                location = ".".join(str(part) for part in item.get("loc", []) if part != "body")
                message = str(item.get("msg", "Invalid value"))
                messages.append(f"{location}: {message}" if location else message)
            else:
                messages.append(str(item))
        return "; ".join(messages) or fallback
    return str(detail)


def backend_request(path, method="GET", payload=None):
    body = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(BACKEND + path, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=BACKEND_TIMEOUT) as response:
            raw = response.read()
            if not raw:
                return None
            try:
                return json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return raw.decode("utf-8", errors="replace")
    except HTTPError as error:
        raw = error.read()
        try:
            data = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            data = {}
        raise APIError(error.code, api_error_message(data, f"Request failed ({error.code})")) from error
    except URLError as error:
        raise APIError(502, f"Could not connect to FastAPI backend at {BACKEND}") from error


def load_employees():
    data = backend_request("/employees")
    if not isinstance(data, list):
        raise APIError(502, "The FastAPI employees endpoint returned an unexpected response")
    return data


def employee_rows(employees):
    if not employees:
        return '<tr><td colspan="5" class="empty">No employees found.</td></tr>'

    rows = []
    for employee in employees:
        employee_id = int(employee.get("id", 0))
        name = str(employee.get("name", ""))
        department = str(employee.get("department", ""))
        salary = employee.get("salary", 0)
        first_letter = name[:1].upper()
        rows.append(
            "<tr>"
            f'<td><div class="person"><span class="person-icon">{escape(first_letter)}</span>{escape(name)}</div></td>'
            f'<td class="id">EMP-{employee_id:03d}</td>'
            f'<td><span class="pill">{escape(department)}</span></td>'
            f'<td class="salary">₹{format_indian_number(float(salary))}</td>'
            '<td class="actions">'
            f'<a class="action" href="/?edit={employee_id}#overlay">Edit</a>'
            '<details class="delete-confirm">'
            '<summary class="action delete">Delete</summary>'
            '<div class="confirm-box">'
            f'<p>Delete {escape(name)}? This cannot be undone.</p>'
            f'<form action="/employees/{employee_id}/delete" method="post">'
            '<button class="action delete" type="submit">Confirm delete</button>'
            '<a class="action" href="/">Cancel</a>'
            '</form></div></details>'
            '</td></tr>'
        )
    return "".join(rows)


def department_options(employees, selected_department):
    departments = sorted({str(employee.get("department", "")) for employee in employees})
    options = ['<option value="">All departments</option>']
    for department in departments:
        selected = " selected" if department == selected_department else ""
        options.append(
            f'<option value="{escape(department)}"{selected}>{escape(department)}</option>'
        )
    return "".join(options), departments


def render_dashboard(search="", department="", edit_id=None, modal_values=None,
                     modal_error="", toast_text="", toast_error=False):
    template = (STATIC / "index.html").read_text(encoding="utf-8")
    employees = []
    api_available = True
    api_message = ""
    try:
        employees = load_employees()
    except APIError as error:
        api_available = False
        api_message = error.message

    selected_employee = None
    if modal_values is not None:
        selected_employee = modal_values
    elif edit_id is not None and api_available:
        selected_employee = next(
            (employee for employee in employees if int(employee.get("id", -1)) == edit_id),
            None
        )
        if selected_employee is None:
            toast_text = "Employee not found."
            toast_error = True

    if api_available:
        search_text = search.strip().lower()
        department_text = department.strip().lower()
        filtered = [
            employee for employee in employees
            if search_text in str(employee.get("name", "")).lower()
            and (not department_text or str(employee.get("department", "")).lower() == department_text)
        ]
        options, departments = department_options(employees, department)
        total_count = str(len(employees))
        department_count = str(len(departments))
        if employees:
            total_salary = sum(float(employee.get("salary", 0)) for employee in employees)
            average_salary = "₹" + format_indian_number(int(total_salary / len(employees) + 0.5))
        else:
            average_salary = "₹0"
        rows = employee_rows(filtered)
        record_count = f'{len(filtered)} record' + ("s" if len(filtered) != 1 else "")
        showing_text = f"Showing {len(filtered)} of {len(employees)} employees"
        connection_class = "online"
        connection_text = "API connected"
    else:
        filtered = []
        options = '<option value="">All departments</option>'
        total_count = department_count = average_salary = "—"
        rows = f'<tr><td colspan="5" class="empty">{escape(api_message)}. Make sure the FastAPI backend is running and BACKEND_URL points to it.</td></tr>'
        record_count = "0 records"
        showing_text = "Showing 0 employees"
        connection_class = ""
        connection_text = "API unavailable"

    if selected_employee is None:
        selected_employee = {}
    employee_id = selected_employee.get("id")
    is_edit = employee_id is not None
    modal_title = "Edit employee" if is_edit else "Add employee"
    save_label = "Update employee" if is_edit else "Save employee"
    form_action = f"/employees/{int(employee_id)}/update" if is_edit else "/employees"
    overlay_class = "open" if (edit_id is not None or modal_error) else ""
    toast_class = "show error-toast" if toast_text and toast_error else ("show" if toast_text else "")

    replacements = {
        "__CONNECTION_CLASS__": connection_class,
        "__CONNECTION_TEXT__": escape(connection_text),
        "__TOTAL_COUNT__": total_count,
        "__DEPARTMENT_COUNT__": department_count,
        "__AVERAGE_SALARY__": average_salary,
        "__RECORD_COUNT__": escape(record_count),
        "__SEARCH_VALUE__": escape(search),
        "__DEPARTMENT_OPTIONS__": options,
        "__EMPLOYEE_ROWS__": rows,
        "__SHOWING_TEXT__": escape(showing_text),
        "__OVERLAY_CLASS__": overlay_class,
        "__MODAL_TITLE__": escape(modal_title),
        "__FORM_ACTION__": escape(form_action),
        "__FORM_NAME__": escape(selected_employee.get("name", "")),
        "__FORM_DEPARTMENT__": escape(selected_employee.get("department", "")),
        "__FORM_SALARY__": escape(selected_employee.get("salary", "")),
        "__FORM_ERROR__": escape(modal_error),
        "__SAVE_LABEL__": escape(save_label),
        "__TOAST_CLASS__": toast_class,
        "__TOAST_TEXT__": escape(toast_text),
    }
    for placeholder, value in replacements.items():
        template = template.replace(placeholder, value)
    return template


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def _send_html(self, content, status=200):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def _proxy(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))) if self.headers.get("Content-Length") else None
        target = BACKEND + self.path
        headers = {}
        for key in ("Content-Type", "Accept", "Authorization"):
            if key in self.headers:
                headers[key] = self.headers[key]
        request = Request(target, data=body, headers=headers, method=self.command)
        try:
            with urlopen(request, timeout=BACKEND_TIMEOUT) as response:
                data = response.read()
                self.send_response(response.status)
                self.send_header("Content-Type", response.headers.get("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except HTTPError as error:
            data = error.read()
            self.send_response(error.code)
            self.send_header("Content-Type", error.headers.get("Content-Type", "application/json"))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except URLError:
            data = json.dumps({"detail": f"Could not connect to FastAPI backend at {BACKEND}"}).encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path == "/":
            query = parse_qs(parsed.query)
            search = query.get("search", [""])[0]
            department = query.get("department", [""])[0]
            edit_value = query.get("edit", [None])[0]
            try:
                edit_id = int(edit_value) if edit_value is not None else None
            except ValueError:
                edit_id = None
            notice_messages = {
                "added": "Employee added successfully",
                "updated": "Employee updated successfully",
                "deleted": "Employee deleted successfully",
            }
            notice = notice_messages.get(query.get("notice", [""])[0], "")
            error_message = query.get("error", [""])[0]
            self._send_html(render_dashboard(
                search=search,
                department=department,
                edit_id=edit_id,
                toast_text=error_message or notice,
                toast_error=bool(error_message),
            ))
        elif parsed.path.startswith("/static/"):
            super().do_GET()
        else:
            self._proxy()

    def do_POST(self):
        parsed = urlsplit(self.path)
        raw_body = self.rfile.read(int(self.headers.get("Content-Length", 0))) if self.headers.get("Content-Length") else b""
        form = parse_qs(raw_body.decode("utf-8", errors="replace"), keep_blank_values=True)
        values = {key: items[-1] for key, items in form.items()}

        if parsed.path == "/employees":
            payload = {
                "name": values.get("name", "").strip(),
                "department": values.get("department", "").strip(),
                "salary": values.get("salary", "").strip(),
            }
            try:
                if payload["salary"].isdigit():
                    payload["salary"] = int(payload["salary"])
                backend_request("/employees", "POST", payload)
                self._redirect("/?notice=added")
            except APIError as error:
                self._send_html(render_dashboard(
                    modal_values=payload,
                    modal_error=error.message,
                ), status=error.status if error.status < 500 else 200)

        else:
            update_match = re.fullmatch(r"/employees/(\d+)/update", parsed.path)
            delete_match = re.fullmatch(r"/employees/(\d+)/delete", parsed.path)
            if update_match:
                employee_id = int(update_match.group(1))
                payload = {
                    "name": values.get("name", "").strip(),
                    "department": values.get("department", "").strip(),
                    "salary": values.get("salary", "").strip(),
                }
                try:
                    if payload["salary"].isdigit():
                        payload["salary"] = int(payload["salary"])
                    backend_request(f"/employees/{employee_id}", "PUT", payload)
                    self._redirect("/?notice=updated")
                except APIError as error:
                    payload["id"] = employee_id
                    self._send_html(render_dashboard(
                        modal_values=payload,
                        modal_error=error.message,
                    ), status=error.status if error.status < 500 else 200)
            elif delete_match:
                employee_id = int(delete_match.group(1))
                try:
                    backend_request(f"/employees/{employee_id}", "DELETE")
                    self._redirect("/?notice=deleted")
                except APIError as error:
                    self._redirect("/?" + urlencode({"error": error.message}))
            else:
                # Preserve the original proxy behavior for other API requests.
                self._proxy()

    def do_PUT(self):
        self._proxy()

    def do_PATCH(self):
        self._proxy()

    def do_DELETE(self):
        self._proxy()


if __name__ == "__main__":
    os.chdir(ROOT)
    print(f"Frontend: http://127.0.0.1:{FRONTEND_PORT}")
    print(f"Proxying API requests to: {BACKEND}")
    ThreadingHTTPServer(("0.0.0.0", FRONTEND_PORT), Handler).serve_forever()

    