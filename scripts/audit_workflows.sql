-- Read-only checks for legacy data that needs staff review.
-- Each result is a count of inconsistent groups or rows, not personal data.
SELECT COUNT(*) AS duplicate_response_groups FROM (
  SELECT Request_ID, Donor_ID FROM donor_response
  GROUP BY Request_ID, Donor_ID HAVING COUNT(*) > 1
) AS duplicates;

SELECT COUNT(*) AS duplicate_active_booking_groups FROM (
  SELECT Response_ID FROM booking
  WHERE Booking_Status IN ('Pending','Confirmed') OR Donation_Status='Completed'
  GROUP BY Response_ID HAVING COUNT(*) > 1
) AS duplicates;

SELECT COUNT(*) AS conflicting_booking_states FROM booking
WHERE (Booking_Status IN ('Cancelled','Rejected') AND Donation_Status IN ('In_Progress','Completed'))
   OR (Donation_Status IN ('In_Progress','Completed') AND Booking_Status <> 'Confirmed');

SELECT COUNT(*) AS closed_requests_with_active_bookings
FROM blood_request q JOIN donor_response r ON r.Request_ID=q.Request_ID
JOIN booking b ON b.Response_ID=r.Response_ID
WHERE q.Request_Status IN ('Cancelled','Rejected','Completed')
  AND (b.Booking_Status='Pending' OR
       (b.Booking_Status='Confirmed' AND b.Donation_Status IN ('Not_Started','In_Progress')));

SELECT COUNT(*) AS completed_requests_without_completed_donation
FROM blood_request q WHERE q.Request_Status='Completed' AND NOT EXISTS (
  SELECT 1 FROM donor_response r JOIN booking b ON b.Response_ID=r.Response_ID
  WHERE r.Request_ID=q.Request_ID AND b.Booking_Status='Confirmed' AND b.Donation_Status='Completed'
);
