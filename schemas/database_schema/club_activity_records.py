# class ActivityDetails(BaseModel):
#     activity_sub_type: Optional[
#         str
#     ]  # bookcourt: category, match_type, training_type, tournament_type
#     managed_by: Optional[str]
#     coach_id: Optional[str]
#     group_id: Optional[str]

#     start_datetime: Optional[int]
#     stop_datetime: Optional[int]
#     court_ids: List[Optional[str]]

#     total_amount: Optional[float]  # total_price, total_amount, amount, price
#     individual_amount: Optional[float]  # price_per_player, individual_amount
#     discount_pct: Optional[float]  # discount, discount

#     cancellation: Optional[CancellationPeriodSchema]
#     code: Optional[str]
#     min_level: Optional[float]
#     max_level: Optional[float]
#     no_of_players: Optional[int]


#     number_of_points: Optional[float]
#     number_of_rounds: Optional[str]
#     is_private: Optional[bool]  # private, private_tournament, private_training
#     description: Optional[str]
