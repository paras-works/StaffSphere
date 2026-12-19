from fastapi import FastAPI,HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel,Field
from typing import Optional
import json

app = FastAPI(description="Employee Management System",title="Employee Management System")

@app.get("/")
def home():

    return {
        "message":"Employee Management System"
    }

@app.get("/employees")
def get_employees():

    with open("employees.json","r") as file:
        employees= json.load(file)

        return employees

@app.get("/employee/{id}")
def get_employee(id:int):

    with open("employees.json","r") as file:
        employees= json.load(file)

        for employee in employees:
            if employee["id"] == id:
                return employee

        raise HTTPException(detail="employee not found",status_code=404)

@app.get("/employees/department/{department}")
def get_employee_department(department:str):

    with open("employees.json","r") as file:
        employees= json.load(file)

    employee_group=[]

    for emp in employees:
        if emp["department"].lower() == department.lower():
            employee_group.append(emp)

    if not employee_group:
        raise HTTPException(detail="employee not found",status_code=404)
        
    return employee_group

@app.get("/employees/search")
def search_employee(name:str):

    with open("employees.json","r") as file:
        employees=json.load(file)

    employee_group=[]

    for emp in employees:
        if emp["name"].lower() == name.lower():
            employee_group.append(emp)

    if not employee_group:
        raise HTTPException(detail="employee not found",status_code=404)

    return employee_group

@app.get("/employees/count")
def count_employee():

    with open("employees.json","r") as file:
        employees= json.load(file)

    employee_count=len(employees)

    return {
        "total employees":employee_count
    }

class Employee(BaseModel):
    name:str=Field(description="enter employee name",min_length=3)
    department:str=Field(description="enter employee department",min_length=2)
    salary:int=Field(description="enter employee salary",gt=0)
    
@app.post("/employees")
def post_employee(employee:Employee):

    with open("employees.json","r") as file:
        employees=json.load(file)

    new_id=max((emp["id"] for emp in employees),default=0)+1

    new_employee={
        "id":new_id,
        **employee.model_dump()
        }

    employees.append(new_employee)

    with open("employees.json","w") as file:
        json.dump(employees,file,indent=4)

        return JSONResponse(
            content={
                "message":"employee added successfully",
                "employee":new_employee
            },status_code=201
        )

@app.put("/employees/{id}")
def put_employee(id:int,employee:Employee):

    with open("employees.json","r") as file:
        employees=json.load(file)

        for index,emp in enumerate(employees):
            if emp["id"] == id:
                updated_employee={
                    "id":id,
                    **employee.model_dump()
                }

                employees[index]=updated_employee

                with open("employees.json","w") as file:
                    json.dump(employees,file,indent=4)

                return JSONResponse(content={
                    "message":"employee updated successfully",
                    "employee":updated_employee
                },status_code=200
                )

        raise HTTPException(detail="employee not found",status_code=404)

class EmployeeUpdate(BaseModel):
    name:Optional[str]=Field(default=None,min_length=3)
    department:Optional[str]=Field(default=None,min_length=2)
    salary:Optional[int]=Field(default=None,gt=0)

@app.patch("/employees/{id}")
def patch_employee(id:int,employee_update:EmployeeUpdate):

    with open("employees.json","r") as file:
        employees=json.load(file)

        for index,emp in enumerate(employees):
            if emp["id"] == id:
                
                updated_data = employee_update.model_dump(exclude_unset=True)
                emp.update(updated_data)

                employees[index] = emp

                with open("employees.json","w") as file:
                    json.dump(employees,file,indent=4)

                return JSONResponse(content={
                    "message":"employee updated successfully",
                    "employee":emp
                },status_code=200
                )

        raise HTTPException(detail="employee not found",status_code=404)

@app.delete("/employees/{id}")
def delete_employee(id:int):

    with open("employees.json","r") as file:
        employees=json.load(file)

        for index,emp in enumerate(employees):
            if emp["id"] == id:
                employees.pop(index)

                with open("employees.json","w") as file:
                    json.dump(employees,file,indent=4)

                return JSONResponse(content={
                    "message":"employee deleted successfully"
                },status_code=200
                )

        raise HTTPException(detail="employee not found",status_code=404)
