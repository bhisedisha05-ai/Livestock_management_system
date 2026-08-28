from abc import ABC, abstractmethod
from dataclasses import dataclass
#boiler Code 

@dataclass
class Notification:
    user_id: int
    phone_number: str
    message: str


class NotificationProvider(ABC):

    @abstractmethod
    def send(self, notification: Notification) -> bool:
        pass


class SMSNotificationProvider(NotificationProvider):

    def send(self, notification: Notification) -> bool:
        # TODO: Replace with actual SMS provider.
        print(
            f"[SMS] user={notification.user_id} "
            f"phone={notification.phone_number} "
            f"message={notification.message}"
        )
        return True


class PushNotificationProvider(NotificationProvider):

    def send(self, notification: Notification) -> bool:
        # TODO: Replace with FCM/APNs/etc.
        print(
            f"[PUSH] user={notification.user_id} "
            f"message={notification.message}"
        )
        return True


class AlertService:

    def __init__(self):
        self.sms_provider = SMSNotificationProvider()
        self.push_provider = PushNotificationProvider()

    def send_unsafe_residue_alert(
        self,
        user,
        animal_id: int,
        test_id: int,
        measured_residue,
        mrl_limit,
    ):
        message = (
            f"Unsafe residue detected for animal {animal_id}. "
            f"Lab test {test_id}: measured residue "
            f"{measured_residue} mg/kg exceeds MRL "
            f"{mrl_limit} mg/kg."
        )

        notification = Notification(
            user_id=user.user_id,
            phone_number=user.phone_number,
            message=message,
        )

        results = {
            "sms": False,
            "push": False,
        }

        try:
            results["sms"] = self.sms_provider.send(notification)
        except Exception as exc:
            print(f"SMS notification failed: {exc}")

        try:
            results["push"] = self.push_provider.send(notification)
        except Exception as exc:
            print(f"Push notification failed: {exc}")

        return results


alert_service = AlertService()