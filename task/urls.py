from django.urls import path
from .views import (
    TaskView,
    PullCaseView,
    TaskStatusView,
    ProductivityView,
    ExportStaffProductivityExcel

)


urlpatterns = [
    path("", TaskView.as_view()),
    path("pull", PullCaseView.as_view()),
    path("productivity", ProductivityView.as_view()),
    path("staff/<int:staff_id>/export",ExportStaffProductivityExcel.as_view()),
    path("staffs/export-selected-report", ExportStaffProductivityExcel.as_view()),
    path("<int:id>", TaskView.as_view()),
    path("<int:id>/status-overview",TaskStatusView.as_view()),

]
