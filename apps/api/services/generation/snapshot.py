"""Save the exact planning inputs used for a generation, including catalogue quotes."""
from services.budget.domain import BudgetAllocation
from services.transport.domain import TransportRecommendation


def planning_snapshot(context, trip):
    result = {}
    budget = getattr(context, "budget_allocation", None)
    if isinstance(budget, BudgetAllocation):
        amounts = {k.value: detail.amount for k, detail in budget.details.items()}
        days = max(1, trip.num_days)

        def amount(key, divisor=1):
            return f"{amounts.get(key, 0) / divisor:.2f}"

        result["budget_allocation"] = dict(
            total_budget=str(trip.total_budget), currency=trip.currency,
            transport_budget=amount("transport"),
            hotel_per_night=amount("accommodation", max(1, days - 1)),
            food_per_day=amount("food", days), activities_per_day=amount("activities", days),
            misc_per_day=amount("misc", days), buffer_amount=amount("emergency"),
            price_bucket="budget" if budget.strategy_name == "backpacker" else budget.strategy_name, daily_breakdown=[],
            is_feasible=budget.is_feasible, feasibility_message=budget.feasibility_message,
        )
    rec = getattr(context, "transport_recommendation", None)
    if isinstance(rec, TransportRecommendation) and rec.selected:
        route = rec.selected.route
        seat = dict(name=route.vehicle_class, display_name=route.vehicle_class,
                    cost_per_person=str(route.total_price), availability=route.availability)
        result["outbound_transport"] = dict(
            selected_option=dict(
                option_id=route.route_id, mode=route.mode, provider_name=route.operator,
                provider_code=route.service_number, provider_type=route.provider_name,
                origin=route.origin, destination=route.destination,
                departure_time=route.departure_time.strftime("%H:%M"),
                arrival_time=route.arrival_time.strftime("%H:%M"),
                duration_minutes=route.total_duration_minutes,
                is_overnight=route.arrival_time < route.departure_time,
                seat_classes=[seat], booking_url=route.booking_url, notes=route.service_name,
            ),
            selected_seat_class=seat, cost_per_person=str(route.total_price),
            total_cost=str(route.total_price * trip.num_travelers),
            reason=rec.selected.reason, alternatives=[],
        )
    return result
