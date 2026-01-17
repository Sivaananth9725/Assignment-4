import streamlit as st
import requests
from datetime import datetime
import os

# Page config
st.set_page_config(page_title="Task Manager", layout="wide")

# Initialize session
if 'token' not in st.session_state:
    st.session_state.token = None
if 'user' not in st.session_state:
    st.session_state.user = None

# API URL
API_URL = "http://localhost:8000"

# Helper function for API calls
def api_call(method, endpoint, data=None, files=None):
    headers = {}
    if st.session_state.token:
        headers = {"Authorization": f"Bearer {st.session_state.token}"}
    
    url = f"{API_URL}{endpoint}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            if files:
                response = requests.post(url, files=files, headers=headers)
            else:
                response = requests.post(url, json=data, headers=headers)
        elif method == "PUT":
            response = requests.put(url, json=data, headers=headers)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers)
        return response
    except Exception as e:
        st.error(f"Connection error: {str(e)}")
        return None

# Login Page
def login_page():
    st.title("Task Manager")
    
    tab1, tab2 = st.tabs(["Login", "Sign Up"])
    
    # Login Tab
    with tab1:
        st.header("Login")
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")
        
        if st.button("Login", type="primary"):
            if email and password:
                data = {"email": email, "password": password}
                response = api_call("POST", "/login", data)
                
                if response:
                    result = response.json()
                    if result.get("success"):
                        st.session_state.token = result["access_token"]
                        st.session_state.user = email
                        st.success("Login successful!")
                        st.rerun()
                    else:
                        st.error(result.get("message", "Login failed"))
                else:
                    st.error("Cannot connect to server")
            else:
                st.warning("Enter email and password")
    
    # Signup Tab
    with tab2:
        st.header("Create Account")
        name = st.text_input("Full Name", key="signup_name")
        email = st.text_input("Email", key="signup_email")
        password = st.text_input("Password", type="password", key="signup_pass")
        confirm_password = st.text_input("Confirm Password", type="password", key="confirm_pass")
        
        if st.button("Sign Up", type="primary"):
            if password != confirm_password:
                st.error("Passwords don't match!")
            elif name and email and password:
                data = {"name": name, "email": email, "password": password}
                response = api_call("POST", "/signup", data)
                
                if response:
                    result = response.json()
                    if result.get("success"):
                        st.success("Account created! Please login.")
                    else:
                        st.error(result.get("message", "Signup failed"))
                else:
                    st.error("Cannot connect to server")
            else:
                st.warning("Fill all fields")

# Main App Page
def main_page():
    # Sidebar
    st.sidebar.title(f"Welcome!")
    st.sidebar.write(f"User: {st.session_state.user}")
    
    if st.sidebar.button("Logout"):
        st.session_state.token = None
        st.session_state.user = None
        st.rerun()
    
    st.sidebar.markdown("---")
    menu = st.sidebar.radio("Menu", [
        "Create Task", 
        "View Tasks", 
        "Edit Task", 
        "Delete Task", 
        "Upload File",
        "Manage Files"
    ])
    
    # Create Task
    if menu == "Create Task":
        st.header("Create New Task")
        
        with st.form("create_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                title = st.text_input("Task Title")
                description = st.text_area("Description", height=100)
            
            with col2:
                duedate = st.date_input("Due Date")
                priority = st.selectbox("Priority", ["Low", "Medium", "High"])
            
            submit = st.form_submit_button("Create Task")
            
            if submit:
                if title and description:
                    task_data = {
                        "title": title,
                        "description": description,
                        "duedate": str(duedate),
                        "priority": priority
                    }
                    response = api_call("POST", "/tasks", task_data)
                    if response:
                        result = response.json()
                        if result.get("success"):
                            st.success(f"Task created! Task ID: {result.get('task_id')}")
                        else:
                            st.error(result.get("message", "Failed to create task"))
                    else:
                        st.error("Cannot connect to server")
                else:
                    st.warning("Please enter title and description")
    
    # View Tasks
    elif menu == "View Tasks":
        st.header("Your Tasks")
        
        response = api_call("GET", "/tasks")
        if response and response.status_code == 200:
            tasks = response.json()
            
            if tasks:
                for task in tasks:
                    with st.expander(f"{task['title']} - {task['priority']} Priority"):
                        st.write(f"**Description:** {task['description']}")
                        st.write(f"**Due Date:** {task['duedate']}")
                        st.write(f"**Status:** {task.get('status', 'Pending')}")
                        st.write(f"**Task ID:** {task['id']}")
                        
                        # Show attached file if exists
                        if task.get('filename'):
                            st.write(f"**Attached File:** {task['filename']}")
                            # Create download link
                            file_url = f"{API_URL}/uploads/{task['filename']}"
                            st.markdown(f"[📎 Download File]({file_url})")
            else:
                st.info("No tasks found. Create your first task!")
        else:
            st.error("Failed to load tasks")
    
    # Edit Task
    elif menu == "Edit Task":
        st.header("Edit Task")
        
        response = api_call("GET", "/tasks")
        if response and response.status_code == 200:
            tasks = response.json()
            
            if tasks:
                task_options = [f"{t['id']}: {t['title']}" for t in tasks]
                selected = st.selectbox("Select Task to Edit", task_options)
                
                if selected:
                    task_id = int(selected.split(":")[0])
                    task = next(t for t in tasks if t['id'] == task_id)
                    
                    with st.form("edit_form"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            new_title = st.text_input("Title", value=task['title'])
                            new_description = st.text_area("Description", value=task['description'], height=100)
                        
                        with col2:
                            new_duedate = st.date_input("Due Date", value=datetime.strptime(task['duedate'], '%Y-%m-%d'))
                            new_priority = st.selectbox("Priority", ["Low", "Medium", "High"], 
                                                      index=["Low", "Medium", "High"].index(task['priority']))
                            new_status = st.selectbox("Status", ["Pending", "In Progress", "Completed"],
                                                     index=["Pending", "In Progress", "Completed"].index(task.get('status', 'Pending')))
                        
                        if st.form_submit_button("Update Task"):
                            update_data = {
                                "title": new_title,
                                "description": new_description,
                                "duedate": str(new_duedate),
                                "priority": new_priority,
                                "status": new_status
                            }
                            response = api_call("PUT", f"/tasks/{task_id}", update_data)
                            if response:
                                result = response.json()
                                if result.get("success"):
                                    st.success("Task updated successfully!")
                                    st.rerun()
                                else:
                                    st.error(result.get("message", "Failed to update"))
                            else:
                                st.error("Cannot connect to server")
            else:
                st.info("No tasks to edit")
    
    # Delete Task
    elif menu == "Delete Task":
        st.header("Delete Task")
        
        response = api_call("GET", "/tasks")
        if response and response.status_code == 200:
            tasks = response.json()
            
            if tasks:
                task_options = [f"{t['id']}: {t['title']}" for t in tasks]
                selected = st.selectbox("Select Task to Delete", task_options)
                
                if selected:
                    task_id = int(selected.split(":")[0])
                    
                    st.warning(f"Are you sure you want to delete task: {selected}?")
                    
                    col1, col2, col3 = st.columns([1, 2, 1])
                    with col2:
                        if st.button("Confirm Delete", type="primary"):
                            response = api_call("DELETE", f"/tasks/{task_id}")
                            if response:
                                result = response.json()
                                if result.get("success"):
                                    st.success("Task deleted successfully!")
                                    st.rerun()
                                else:
                                    st.error(result.get("message", "Failed to delete"))
                            else:
                                st.error("Cannot connect to server")
            else:
                st.info("No tasks to delete")
    
    # Upload File to Task
    elif menu == "Upload File":
        st.header("Upload File to Task")
        
        response = api_call("GET", "/tasks")
        if response and response.status_code == 200:
            tasks = response.json()
            
            if tasks:
                task_options = [f"{t['id']}: {t['title']}" for t in tasks]
                selected = st.selectbox("Select Task", task_options)
                
                if selected:
                    task_id = int(selected.split(":")[0])
                    task = next(t for t in tasks if t['id'] == task_id)
                    
                    # Show current file if exists
                    if task.get('filename'):
                        st.info(f"📎 Current file attached: {task['filename']}")
                        file_url = f"{API_URL}/uploads/{task['filename']}"
                        st.markdown(f"[Download current file]({file_url})")
                    
                    st.markdown("---")
                    
                    # File uploader
                    uploaded_file = st.file_uploader(
                        "Choose a file to upload", 
                        type=['pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp'],
                        help="Upload PDF or image files only"
                    )
                    
                    if uploaded_file is not None:
                        # Show file details
                        st.write(f"**File Name:** {uploaded_file.name}")
                        st.write(f"**File Size:** {uploaded_file.size / 1024:.2f} KB")
                        
                        if st.button("Upload File", type="primary"):
                            files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
                            response = api_call("POST", f"/tasks/{task_id}/upload", files=files)
                            
                            if response:
                                result = response.json()
                                if result.get("success"):
                                    st.success("File uploaded successfully!")
                                    st.rerun()
                                else:
                                    st.error(result.get("message", "Upload failed"))
                            else:
                                st.error("Cannot connect to server")
            else:
                st.info("Create a task first to upload files")
    
    # Manage Files
    elif menu == "Manage Files":
        st.header("Manage Task Files")
        
        response = api_call("GET", "/tasks")
        if response and response.status_code == 200:
            tasks = response.json()
            
            if tasks:
                # Filter tasks with files
                tasks_with_files = [t for t in tasks if t.get('filename')]
                
                if tasks_with_files:
                    st.subheader("Tasks with Attached Files")
                    
                    for task in tasks_with_files:
                        col1, col2, col3 = st.columns([3, 1, 1])
                        
                        with col1:
                            st.write(f"**{task['title']}** (ID: {task['id']})")
                            st.write(f"File: {task['filename']}")
                        
                        with col2:
                            file_url = f"{API_URL}/uploads/{task['filename']}"
                            st.markdown(f"[Download]({file_url})", unsafe_allow_html=True)
                        
                        with col3:
                            if st.button("Remove", key=f"remove_{task['id']}"):
                                # Remove file from task (update task with null filename)
                                update_data = {"filename": None}
                                response = api_call("PUT", f"/tasks/{task['id']}", update_data)
                                if response:
                                    result = response.json()
                                    if result.get("success"):
                                        st.success("File removed from task!")
                                        st.rerun()
                                    else:
                                        st.error("Failed to remove file")
                                else:
                                    st.error("Cannot connect to server")
                        
                        st.markdown("---")
                else:
                    st.info("No tasks have attached files yet")
            else:
                st.info("No tasks found")
        else:
            st.error("Failed to load tasks")

# Main app logic
if not st.session_state.token:
    login_page()
else:
    main_page()