# run.py
import uvicorn

if __name__ == "__main__":
    # app location: "app.main:app"
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)


# "organization_name": "MyNewOrg",
#  "email": "admin@myneworg.com",
#  "password": "MyNewStrongPass!234"
#
#
#  {
#     "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhZG1pbl9pZCI6IjY5M2IwZjM4MzNiNDVjOTYwZmM0YjZjZCIsIm9yZ19uYW1lIjoiTXlOZXdPcmciLCJleHAiOjE3NjU0ODM0ODl9.ztTDli8qp68AM36E-gN7A5akDChMp5Dk24ovfzXx6JY",
#     "token_type": "bearer",
#     "expires_in": 60

#{
#  "title": "Test Product",
#  "price": 100,
#  "category": "Electronics"

#   {
#     "message": "Item created",
#     "id": "693b16a3108c7824410361ad"
# }
#
# }