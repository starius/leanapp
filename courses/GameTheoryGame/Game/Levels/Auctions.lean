import Game.Levels.Auctions.L01
import Game.Levels.Auctions.L02
import Game.Levels.Auctions.L03
import Game.Levels.Auctions.L04

World "Auctions"
Title "Second-price auctions"
Introduction "In a sealed-bid auction each bidder submits a bid without seeing the others’ bids. The highest bid wins. Under the second-price rule, the winner pays the highest bid among the other bidders. This creates a gap between the bid that decides who wins and the price the winner pays.

Study one bidder with a private value for the item. Assume this bidder wins ties, losing costs nothing, and there are no budgets or effects from which rival wins. We use integer values and bids. By holding the highest rival bid fixed at an arbitrary number, we can compare strategies without guessing its probability distribution."
