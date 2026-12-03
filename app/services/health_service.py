class HealthService:

    @staticmethod
    def check_health():
        return {
            "status": "success",
            "message": "Backend is running",
            "version": "1.0.0"
        }