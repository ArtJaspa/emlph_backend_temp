
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import ContactMessageSerializer
from django.core.mail import send_mail

class ContactMessageView(APIView):
    def post(self, request):
        serializer = ContactMessageSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            send_mail(
                subject=f"New message from {serializer.validated_data['name']}",
                message=serializer.validated_data['message'],
                from_email=serializer.validated_data['email'],
                recipient_list=['empowerlawph8@gmail.com'],
            )
            return Response({"detail": "Message received!"}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
