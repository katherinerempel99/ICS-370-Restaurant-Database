from uuid import uuid4
from django.db import connection, transaction


class InquiryHandler:

    def addInquiry(self, storeID, firstName, lastName,
                   phoneNumber, email, description,
                   inquiryDate, inquiryTime):

        inquiryID = "Q" + uuid4().hex[:7].upper()

        with transaction.atomic():
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO Inquiry
                        (inquiryID, iTime, iDate, storeID)
                    VALUES (%s, %s, %s, %s)
                    """,
                    [inquiryID, inquiryTime, inquiryDate, storeID]
                )

                cursor.execute(
                    """
                    INSERT INTO InquiryDescription
                        (inquiryID, phoneNumber, firstName,
                         lastName, IEmail, iDescription)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    [inquiryID, phoneNumber, firstName,
                     lastName, email, description]
                )

        return inquiryID

    def getInquiryData(self, inquiryID=None):

        query = """
            SELECT
                i.inquiryID,
                i.iDate,
                i.iTime,
                i.storeID,
                s.address,
                d.firstName,
                d.lastName,
                d.phoneNumber,
                d.IEmail,
                d.iDescription
            FROM Inquiry AS i
            INNER JOIN InquiryDescription AS d
                ON i.inquiryID = d.inquiryID
            INNER JOIN Store AS s
                ON i.storeID = s.storeID
        """

        parameters = []

        if inquiryID is not None:
            query += " WHERE i.inquiryID = %s"
            parameters.append(inquiryID)

        query += " ORDER BY i.iDate, i.iTime, i.inquiryID"

        with connection.cursor() as cursor:
            cursor.execute(query, parameters)

            columns = [column[0] for column in cursor.description]

            return [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

    def manageInquiry(self):
        return self.getInquiryData()

    def rejectInquiry(self, inquiryID):

        with transaction.atomic():
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT inquiryID
                    FROM Inquiry WITH (UPDLOCK, HOLDLOCK)
                    WHERE inquiryID = %s
                    """,
                    [inquiryID]
                )

                if cursor.fetchone() is None:
                    return False

                cursor.execute(
                    "DELETE FROM InquiryEvents WHERE inquiryID = %s",
                    [inquiryID]
                )

                cursor.execute(
                    "DELETE FROM InquiryDescription WHERE inquiryID = %s",
                    [inquiryID]
                )

                cursor.execute(
                    "DELETE FROM Inquiry WHERE inquiryID = %s",
                    [inquiryID]
                )

        return True

    def acceptInquiry(self, inquiryID):

        with transaction.atomic():
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT inquiryID
                    FROM Inquiry WITH (UPDLOCK, HOLDLOCK)
                    WHERE inquiryID = %s
                    """,
                    [inquiryID]
                )

                if cursor.fetchone() is None:
                    return False

                inquiries = self.getInquiryData(inquiryID)

                if not inquiries:
                    return False

                inquiry = inquiries[0]

                eventID = "E" + uuid4().hex[:7].upper()
                eventName = "Event - " + inquiryID

                description = (
                    f"Customer: {inquiry['firstName']} "
                    f"{inquiry['lastName']}\n"
                    f"Phone: {inquiry['phoneNumber']}\n"
                    f"Email: {inquiry['IEmail']}\n"
                    f"Details: {inquiry['iDescription']}"
                )

                cursor.execute(
                    """
                    INSERT INTO Event
                        (eventID, eventName, eDate, eTime,
                         category, storeID)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    [
                        eventID,
                        eventName,
                        inquiry["iDate"],
                        inquiry["iTime"],
                        "Private Event",
                        inquiry["storeID"]
                    ]
                )

                cursor.execute(
                    """
                    INSERT INTO EventDescription
                        (eventID, eDescription, eventName, eLocation)
                    VALUES (%s, %s, %s, %s)
                    """,
                    [
                        eventID,
                        description,
                        eventName,
                        inquiry["address"][:64]
                    ]
                )

                if not self.rejectInquiry(inquiryID):
                    raise RuntimeError("Unable to remove inquiry.")

        return True