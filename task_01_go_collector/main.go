package main

import (
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"sync"
	"time"
)

type Review struct {
	ID          int       `json:"id"`
	SKU         string    `json:"sku"`
	Marketplace string    `json:"marketplace"`
	Rating      int       `json:"rating"`
	Text        string    `json:"text"`
	Date        time.Time `json:"date"`
	Likes       int       `json:"likes"`
}

var reviewTexts = []string{
	"Отличный товар, рекомендую к покупке!",
	"Доставка быстрая, упаковка целая.",
	"Нормальный продукт за свои деньги.",
	"Немного не совпало с описанием, но в целом ок.",
	"Качество отличное, буду заказывать ещё.",
	"Товар пришёл бракованный, пришлось вернуть.",
	"Хороший продавец, быстро отправил.",
	"Не понравился запах, хотя материал неплохой.",
	"Всё супер, спасибо продавцу!",
	"Заказала второй раз, очень довольна.",
}

var skus = []string{"SKU-001", "SKU-002", "SKU-003", "SKU-004", "SKU-005"}

func emulateEndpoint(url string, reviewsCh chan<- Review, wg *sync.WaitGroup) {
	defer wg.Done()

	baseTime := time.Date(2025, 1, 1, 0, 0, 0, 0, time.UTC)
	marketplace := "Wildberries"
	if url == "https://api.ozon.ru/reviews" {
		marketplace = "Ozon"
	}

	for i := 0; i < 20; i++ {
		sku := skus[rand.Intn(len(skus))]
		review := Review{
			ID:          rand.Intn(1_000_000) + i,
			SKU:         sku,
			Marketplace: marketplace,
			Rating:      rand.Intn(5) + 1,
			Text:        reviewTexts[rand.Intn(len(reviewTexts))],
			Date:        baseTime.Add(time.Duration(rand.Intn(365*2)) * 24 * time.Hour),
			Likes:       rand.Intn(500),
		}
		reviewsCh <- review
		time.Sleep(time.Duration(rand.Intn(50)+10) * time.Millisecond)
	}

	fmt.Printf("[%s] Сбор завершён, отправлено 20 отзывов\n", url)
}

func main() {
	rand.Seed(time.Now().UnixNano())

	urls := []string{
		"https://api.wildberries.ru/reviews",
		"https://api.ozon.ru/reviews",
	}

	reviewsCh := make(chan Review, 200)
	var wg sync.WaitGroup

	for _, url := range urls {
		wg.Add(1)
		go emulateEndpoint(url, reviewsCh, &wg)
	}

	go func() {
		wg.Wait()
		close(reviewsCh)
	}()

	file, err := os.Create("reviews_raw.json")
	if err != nil {
		panic(err)
	}
	defer file.Close()

	encoder := json.NewEncoder(file)
	count := 0
	for review := range reviewsCh {
		if err := encoder.Encode(review); err != nil {
			panic(err)
		}
		count++
	}

	fmt.Printf("Всего собрано и сохранено отзывов: %d\n", count)
}
