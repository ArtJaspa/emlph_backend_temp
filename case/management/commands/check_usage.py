import os
import psutil
import time
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = "Check CPU and memory usage of the Django process"

    def handle(self, *args, **kwargs):
        process = psutil.Process(os.getpid())

        # First call initializes internal times
        process.cpu_percent(interval=None)

        # Simulate CPU work
        start = time.time()
        while time.time() - start < 1:
            _ = sum(i * i for i in range(10000))

        # Now get actual CPU usage
        cpu_usage = process.cpu_percent(interval=None)
        memory_info = process.memory_info()

        self.stdout.write(f"CPU usage: {cpu_usage}%")
        self.stdout.write(f"Memory RSS: {memory_info.rss / (1024 * 1024):.2f} MB")
        self.stdout.write(f"Memory Heap: {memory_info.vms / (1024 * 1024):.2f} MB")
