from .admin_schemas import Classes, Default, Documents, GroupAbsences, Groups, Login, Rooms, ShortenLessons, Subjects, Substitutions, Teachers, Timetable as AdminTimetable, InterclassMatch, RoomReservations
from .public_schemas import Bells, InterclassMatches, RoomReservation, Timetable as PublicTimetable, Contact

# Re-export for backward compatibility
Timetable = AdminTimetable
